import json
import logging
from copy import deepcopy
from typing import Any

from sqlalchemy import select

from app.agents.base_agent import BaseAgent
from app.context import CampaignContext
from app.database import AsyncSessionLocal
from app.models.campaign import Campaign, CampaignStatus
from app.registry import AgentRegistry
from app.jobs import JobQueue, JobStatus

logger = logging.getLogger(__name__)

_TOOLS = [
    {
        "name": "load_context",
        "description": "Load brand config, product details, latest competitor summary, and latest resonance context.",
        "input_schema": {
            "type": "object",
            "properties": {
                "brand_id":   {"type": "number"},
                "product_id": {"type": "number"},
            },
            "required": ["brand_id", "product_id"],
        },
    },
    {
        "name": "run_caption_agent",
        "description": "Generate 3 Instagram caption variants (A, B, C).",
        "input_schema": {
            "type": "object",
            "properties": {
                "post_goal":       {"type": "string"},
                "override_notes":  {"type": "string"},
            },
            "required": ["post_goal"],
        },
    },
    {
        "name": "run_graphic_prompt_agent",
        "description": "Generate image creative brief for one caption variant. Call this once per variant (A, B, C).",
        "input_schema": {
            "type": "object",
            "properties": {
                "caption_variant": {"type": "string", "enum": ["A", "B", "C"]},
                "campaign_id":     {"type": "number"},
            },
            "required": ["caption_variant", "campaign_id"],
        },
    },
    {
        "name": "run_calendar_agent",
        "description": "Schedule the campaign in the content calendar.",
        "input_schema": {
            "type": "object",
            "properties": {
                "week_start": {"type": "string", "description": "YYYY-MM-DD (Monday)"},
            },
            "required": [],
        },
    },
    {
        "name": "run_website_agent",
        "description": "Generate product website copy.",
        "input_schema": {
            "type": "object",
            "properties": {
                "section": {"type": "string", "enum": ["hero", "product", "about"], "default": "product"},
            },
            "required": ["section"],
        },
    },
    {
        "name": "save_campaign_package",
        "description": "Finalise and save the campaign package.",
        "input_schema": {
            "type": "object",
            "properties": {
                "summary": {"type": "string"},
            },
            "required": ["summary"],
        },
    },
]


class OrchestratorAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__(skill_name="orchestrator", tools=_TOOLS)
        self.campaign_id: int | None = None
        self.campaign_results: dict = {}
        self.job_id: str | None = None

    def _progress(self, step: str, message: str) -> None:
        if self.job_id:
            JobQueue.update(self.job_id, JobStatus.RUNNING,
                            progress={"step": step, "message": message})

    async def execute_tool(self, name: str, input: dict[str, Any]) -> str:
        ctx: CampaignContext = self._current_context  # type: ignore[assignment]

        # ── load_context ──────────────────────────────────────────────────────
        if name == "load_context":
            from app.models.brand import Brand
            from app.models.product import Product
            from app.models.competitor import CompetitorSnapshot
            from app.models.listening import ListeningSnapshot

            brand_id = int(input["brand_id"])
            product_id = int(input["product_id"])

            async with AsyncSessionLocal() as session:
                brand = (await session.execute(
                    select(Brand).where(Brand.id == brand_id)
                )).scalar_one_or_none()
                product = (await session.execute(
                    select(Product).where(Product.id == product_id)
                )).scalar_one_or_none()
                competitor = (await session.execute(
                    select(CompetitorSnapshot)
                    .where(CompetitorSnapshot.brand_id == brand_id)
                    .order_by(CompetitorSnapshot.created_at.desc()).limit(1)
                )).scalar_one_or_none()
                listening = (await session.execute(
                    select(ListeningSnapshot)
                    .where(ListeningSnapshot.brand_id == brand_id)
                    .order_by(ListeningSnapshot.created_at.desc()).limit(1)
                )).scalar_one_or_none()

            if brand:
                ctx.brand = {
                    "id": brand.id, "name": brand.name, "handle": brand.handle,
                    "tone": brand.tone, "voice_config": brand.voice_config,
                    "target_audience": brand.target_audience, "language_mix": brand.language_mix,
                }
            if product:
                ctx.product = {
                    "id": product.id, "name": product.name, "color": product.color,
                    "material": product.material,
                    "price": str(product.price) if product.price else None,
                    "notes": product.notes, "photo_url": product.photo_url,
                }
            if competitor:
                ctx.competitor_summary = competitor.trend_summary
            if listening:
                ctx.resonance_context = listening.resonance_scores

            self._progress("context_loaded", "Brand context loaded")
            return json.dumps({
                "brand": ctx.brand,
                "product": ctx.product,
                "competitor_summary": ctx.competitor_summary,
                "resonance_context": ctx.resonance_context,
            }, ensure_ascii=False)

        # ── run_caption_agent ─────────────────────────────────────────────────
        if name == "run_caption_agent":
            self._progress("caption_agent", "Generating captions...")
            ctx.post_goal = input.get("post_goal", ctx.post_goal)
            ctx.override_notes = input.get("override_notes")
            try:
                agent = AgentRegistry.get("caption")
                result = await agent.run(
                    user_message="Generate Instagram captions for this product following your workflow.",
                    context=ctx,
                )
                if result.success:
                    output = dict(result.output)
                    if hasattr(agent, "_saved_data") and agent._saved_data:
                        output["variants"] = agent._saved_data
                    output.pop("messages", None)
                    self.campaign_results["captions"] = output
                    return json.dumps({"success": True, "output": output}, ensure_ascii=False)
                return json.dumps({"error": result.error})
            except Exception as e:
                logger.error("run_caption_agent failed: %s", e)
                return json.dumps({"error": str(e)})

        # ── run_graphic_prompt_agent ──────────────────────────────────────────
        if name == "run_graphic_prompt_agent":
            variant: str = input.get("caption_variant", "A")
            campaign_id_in: int = self.campaign_id or int(input.get("campaign_id", 1))

            self._progress(f"graphic_prompt_{variant}",
                           f"Creating image brief for Variant {variant}...")

            variant_key_map = {"A": "variant_a", "B": "variant_b", "C": "variant_c"}
            captions_data = self.campaign_results.get("captions", {})
            variants = captions_data.get("variants", {})
            variant_text = variants.get(variant_key_map.get(variant, "variant_a"), "")

            variant_ctx = deepcopy(ctx)
            variant_ctx.captions = [{"variant": variant, "text": variant_text}]
            variant_ctx.campaign_id = campaign_id_in

            try:
                agent = AgentRegistry.get("graphic_prompt")
                result = await agent.run(
                    user_message=(
                        f"Generate an image creative brief for caption variant {variant}. "
                        f"Campaign ID: {campaign_id_in}. "
                        f"Product ID: {ctx.product['id'] if ctx.product else 1}."
                    ),
                    context=variant_ctx,
                )
                key = f"graphic_prompt_{variant}"
                if result.success:
                    out = dict(result.output)
                    out.pop("messages", None)
                    if hasattr(agent, "last_graphic_id") and agent.last_graphic_id:
                        out["graphic_id"] = agent.last_graphic_id
                    self.campaign_results[key] = out
                    return json.dumps({"success": True, "output": out}, ensure_ascii=False)
                self.campaign_results[key] = {"error": result.error}
                return json.dumps({"warning": "Prompt generation failed", "error": result.error})
            except Exception as e:
                logger.error("run_graphic_prompt_agent(%s) failed: %s", variant, e)
                self.campaign_results[f"graphic_prompt_{variant}"] = {"error": str(e)}
                return json.dumps({"warning": "Prompt generation failed", "error": str(e)})

        # ── run_calendar_agent ────────────────────────────────────────────────
        if name == "run_calendar_agent":
            self._progress("calendar_agent", "Scheduling calendar slot...")
            from datetime import date, timedelta
            week_start_str = input.get("week_start")
            if not week_start_str:
                today = date.today()
                days = (7 - today.weekday()) % 7 or 7
                week_start_str = (today + timedelta(days=days)).isoformat()

            cal_ctx = deepcopy(ctx)
            cal_ctx.campaign_id = self.campaign_id
            cal_ctx.captions = self.campaign_results.get("captions", {}).get("variants")

            try:
                agent = AgentRegistry.get("calendar")
                result = await agent.run(
                    user_message=f"Plan this week's Instagram content calendar starting {week_start_str}.",
                    context=cal_ctx,
                )
                if result.success:
                    out = dict(result.output)
                    out.pop("messages", None)
                    self.campaign_results["calendar"] = out
                    return json.dumps({"success": True, "output": out}, ensure_ascii=False)
                return json.dumps({"error": result.error})
            except Exception as e:
                logger.error("run_calendar_agent failed: %s", e)
                return json.dumps({"error": str(e)})

        # ── run_website_agent ─────────────────────────────────────────────────
        if name == "run_website_agent":
            self._progress("website_agent", "Writing website copy...")
            section: str = input.get("section", "product")

            web_ctx = deepcopy(ctx)
            web_ctx.campaign_id = self.campaign_id

            try:
                agent = AgentRegistry.get("website")
                result = await agent.run(
                    user_message=f"Generate {section} copy for this product.",
                    context=web_ctx,
                )
                if result.success:
                    out = dict(result.output)
                    out.pop("messages", None)
                    if hasattr(agent, "_saved_content_id"):
                        out["content_id"] = agent._saved_content_id
                    self.campaign_results["website_copy"] = out
                    return json.dumps({"success": True, "output": out}, ensure_ascii=False)
                return json.dumps({"error": result.error})
            except Exception as e:
                logger.error("run_website_agent failed: %s", e)
                return json.dumps({"error": str(e)})

        # ── save_campaign_package ─────────────────────────────────────────────
        if name == "save_campaign_package":
            self._progress("saving", "Saving campaign package...")
            summary: str = input.get("summary", "Campaign generated")
            campaign_id = self.campaign_id or ctx.campaign_id

            async with AsyncSessionLocal() as session:
                if campaign_id:
                    result_q = await session.execute(
                        select(Campaign).where(Campaign.id == campaign_id)
                    )
                    campaign = result_q.scalar_one_or_none()
                    if campaign:
                        campaign.status = CampaignStatus.ready
                        campaign.context_snapshot = self.campaign_results
                        await session.commit()

            return json.dumps({
                "success": True,
                "campaign_id": campaign_id,
                "summary": summary,
            })

        return json.dumps({"error": f"Unknown tool: {name}"})
