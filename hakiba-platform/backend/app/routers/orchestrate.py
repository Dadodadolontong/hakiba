import logging
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.context import CampaignContext
from app.database import get_db
from app.jobs import JobQueue, JobStatus
from app.models.brand import Brand
from app.models.calendar_slot import CalendarSlot
from app.models.campaign import Campaign, CampaignStatus
from app.models.content import GeneratedContent, ContentType, ContentStatus
from app.models.graphic import Graphic
from app.models.product import Product
from app.registry import AgentRegistry

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/orchestrate", tags=["orchestrate"])


class LaunchCampaignRequest(BaseModel):
    brand_id: int = 1
    product_id: int
    post_goal: str = "sell"
    override_notes: Optional[str] = None


class ApproveRequest(BaseModel):
    approved_variants: list[str] = ["A", "B", "C"]


async def _run_orchestration(
    job_id: str,
    campaign_id: int,
    context: CampaignContext,
) -> None:
    JobQueue.update(job_id, JobStatus.RUNNING,
                    progress={"step": "starting", "message": "Initialising campaign..."})
    try:
        agent = AgentRegistry.get("orchestrator")
        agent.campaign_id = campaign_id
        agent.job_id = job_id

        result = await agent.run(
            user_message=(
                f"Launch complete campaign for product_id {context.product['id']}. "
                f"Post goal: {context.post_goal}. Campaign ID: {campaign_id}. "
                f"Run ALL sub-agents in order: captions → graphic prompts (A,B,C) → calendar → website → save."
            ),
            context=context,
        )

        if result.success:
            output = {"campaign_id": campaign_id}
            if hasattr(agent, "campaign_results"):
                output["campaign_results"] = agent.campaign_results
            JobQueue.update(job_id, JobStatus.COMPLETE,
                            result=output,
                            progress={"step": "complete", "message": "Campaign ready for review"})
        else:
            JobQueue.update(job_id, JobStatus.FAILED, error=result.error)
    except Exception as exc:
        logger.exception("Orchestration job %s failed", job_id)
        JobQueue.update(job_id, JobStatus.FAILED, error=str(exc))


@router.post("/launch-campaign", status_code=status.HTTP_202_ACCEPTED)
async def launch_campaign(
    payload: LaunchCampaignRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    product_r = await db.execute(select(Product).where(Product.id == payload.product_id))
    product = product_r.scalar_one_or_none()
    if not product:
        raise HTTPException(404, "Product not found")

    brand_r = await db.execute(select(Brand).where(Brand.id == payload.brand_id))
    brand = brand_r.scalar_one_or_none()
    if not brand:
        raise HTTPException(404, "Brand not found")

    campaign = Campaign(
        brand_id=brand.id,
        product_id=product.id,
        post_goal=payload.post_goal,
        status=CampaignStatus.generating,
        override_notes=payload.override_notes,
    )
    db.add(campaign)
    await db.flush()
    await db.refresh(campaign)
    campaign_id = campaign.id
    await db.commit()

    context = CampaignContext(
        brand={
            "id": brand.id, "name": brand.name, "handle": brand.handle,
            "tone": brand.tone, "voice_config": brand.voice_config,
            "target_audience": brand.target_audience, "language_mix": brand.language_mix,
        },
        product={
            "id": product.id, "name": product.name, "color": product.color,
            "material": product.material,
            "price": str(product.price) if product.price else None,
            "notes": product.notes, "photo_url": product.photo_url,
        },
        post_goal=payload.post_goal,
        override_notes=payload.override_notes,
        campaign_id=campaign_id,
    )

    job_id = JobQueue.create()
    background_tasks.add_task(_run_orchestration, job_id, campaign_id, context)
    return {"job_id": job_id, "campaign_id": campaign_id}


@router.get("/jobs/{job_id}")
async def get_job(job_id: str):
    job = JobQueue.get(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    return {
        "status": job.status.value,
        "progress": job.progress,
        "result": job.result,
        "error": job.error,
    }


@router.get("/campaigns/{campaign_id}")
async def get_campaign_package(campaign_id: int, db: AsyncSession = Depends(get_db)):
    campaign_r = await db.execute(select(Campaign).where(Campaign.id == campaign_id))
    campaign = campaign_r.scalar_one_or_none()
    if not campaign:
        raise HTTPException(404, "Campaign not found")

    captions_r = await db.execute(
        select(GeneratedContent).where(
            GeneratedContent.campaign_id == campaign_id,
            GeneratedContent.content_type == ContentType.caption,
        )
    )
    captions = captions_r.scalars().all()

    web_r = await db.execute(
        select(GeneratedContent).where(
            GeneratedContent.campaign_id == campaign_id,
            GeneratedContent.content_type == ContentType.website_copy,
        )
    )
    website_copy = web_r.scalars().all()

    graphics_r = await db.execute(
        select(Graphic).where(Graphic.campaign_id == campaign_id)
    )
    graphics = graphics_r.scalars().all()

    slots_r = await db.execute(
        select(CalendarSlot).where(CalendarSlot.campaign_id == campaign_id)
    )
    calendar_slots = slots_r.scalars().all()

    def _content_dict(c):
        return {
            "id": c.id, "content_type": c.content_type.value,
            "channel": c.channel.value, "variant": c.variant,
            "content": c.content, "status": c.status.value,
            "skill_used": c.skill_used,
            "improvement_suggestions": c.improvement_suggestions,
        }

    def _graphic_dict(g):
        return {
            "id": g.id,
            "brand_id": g.brand_id,
            "product_id": g.product_id,
            "campaign_id": g.campaign_id,
            "caption_variant": g.caption_variant,
            "image_prompt": g.image_prompt,
            "prompt_style": g.prompt_style,
            "format": g.format,
            "upload_url": g.upload_url,
            "upload_filename": g.upload_filename,
            "engine": g.engine,
            "status": g.status,
        }

    def _slot_dict(s):
        return {
            "id": s.id, "scheduled_day": s.scheduled_day,
            "scheduled_date": str(s.scheduled_date),
            "scheduled_time": s.scheduled_time,
            "channel": s.channel, "post_type": s.post_type,
            "caption_variant": s.caption_variant,
            "rationale": s.rationale, "status": s.status,
        }

    return {
        "campaign": {
            "id": campaign.id, "brand_id": campaign.brand_id,
            "product_id": campaign.product_id, "post_goal": campaign.post_goal,
            "status": campaign.status.value,
            "override_notes": campaign.override_notes,
            "context_snapshot": campaign.context_snapshot,
            "approved_at": campaign.approved_at,
            "posted_at": campaign.posted_at,
        },
        "captions": [_content_dict(c) for c in captions],
        "website_copy": [_content_dict(c) for c in website_copy],
        "graphics": [_graphic_dict(g) for g in graphics],
        "calendar_slots": [_slot_dict(s) for s in calendar_slots],
    }


@router.put("/campaigns/{campaign_id}/approve")
async def approve_campaign(
    campaign_id: int,
    payload: ApproveRequest,
    db: AsyncSession = Depends(get_db),
):
    campaign_r = await db.execute(select(Campaign).where(Campaign.id == campaign_id))
    campaign = campaign_r.scalar_one_or_none()
    if not campaign:
        raise HTTPException(404, "Campaign not found")

    campaign.status = CampaignStatus.approved
    campaign.approved_at = datetime.utcnow()

    if payload.approved_variants:
        content_r = await db.execute(
            select(GeneratedContent).where(
                GeneratedContent.campaign_id == campaign_id,
                GeneratedContent.variant.in_(payload.approved_variants),
            )
        )
        for c in content_r.scalars().all():
            c.status = ContentStatus.approved

    await db.commit()
    return {
        "campaign_id": campaign_id,
        "status": campaign.status.value,
        "approved_variants": payload.approved_variants,
    }
