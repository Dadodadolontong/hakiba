import asyncio
import logging

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.context import CampaignContext
from app.database import get_db
from app.jobs import Job, JobQueue, JobStatus
from app.models.brand import Brand
from app.models.content import GeneratedContent, ContentStatus
from app.models.product import Product
from app.registry import AgentRegistry

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1", tags=["captions"])


class GenerateCaptionsRequest(BaseModel):
    product_id: int
    post_goal: str = "sell"
    override_notes: str | None = None


async def _run_caption_job(job_id: str, context: CampaignContext) -> None:
    JobQueue.update(job_id, JobStatus.RUNNING)
    try:
        agent = AgentRegistry.get("caption")
        result = await agent.run(
            user_message="Generate Instagram captions for this product following your workflow.",
            context=context,
        )
        if result.success:
            output = dict(result.output)
            # Merge structured variant data saved by the agent's tool call
            if hasattr(agent, "_saved_data") and agent._saved_data:
                output["variants"] = agent._saved_data
            output.pop("messages", None)  # drop raw messages — not needed in job result
            JobQueue.update(job_id, JobStatus.COMPLETE, result=output)
        else:
            JobQueue.update(job_id, JobStatus.FAILED, error=result.error)
    except Exception as exc:
        logger.exception("Caption job %s failed", job_id)
        JobQueue.update(job_id, JobStatus.FAILED, error=str(exc))


@router.post("/generate/captions", status_code=status.HTTP_202_ACCEPTED)
async def generate_captions(
    payload: GenerateCaptionsRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    # Load product
    product_result = await db.execute(select(Product).where(Product.id == payload.product_id))
    product = product_result.scalar_one_or_none()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    # Load brand
    brand_result = await db.execute(select(Brand).where(Brand.id == product.brand_id))
    brand = brand_result.scalar_one_or_none()
    if not brand:
        raise HTTPException(status_code=404, detail="Brand not found")

    context = CampaignContext(
        brand={
            "id": brand.id,
            "name": brand.name,
            "handle": brand.handle,
            "tone": brand.tone,
            "voice_config": brand.voice_config,
            "target_audience": brand.target_audience,
            "language_mix": brand.language_mix,
        },
        product={
            "id": product.id,
            "name": product.name,
            "color": product.color,
            "material": product.material,
            "price": str(product.price) if product.price else None,
            "notes": product.notes,
            "photo_url": product.photo_url,
        },
        post_goal=payload.post_goal,
        override_notes=payload.override_notes,
    )

    job_id = JobQueue.create()
    background_tasks.add_task(_run_caption_job, job_id, context)

    return {"job_id": job_id}


@router.get("/jobs/{job_id}")
async def get_job(job_id: str):
    job: Job | None = JobQueue.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return {
        "job_id": job.id,
        "status": job.status,
        "result": job.result,
        "error": job.error,
        "progress": job.progress,
    }


@router.put("/content/{content_id}/approve")
async def approve_content(content_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(GeneratedContent).where(GeneratedContent.id == content_id)
    )
    content = result.scalar_one_or_none()
    if not content:
        raise HTTPException(status_code=404, detail="Content not found")
    content.status = ContentStatus.approved
    await db.flush()
    await db.refresh(content)
    return {"id": content.id, "status": content.status}
