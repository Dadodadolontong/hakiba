import json
import logging
from datetime import date, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.base_agent import BaseAgent
from app.context import CampaignContext
from app.database import AsyncSessionLocal
from app.models.calendar_slot import CalendarSlot
from app.models.product import Product, ProductStatus

logger = logging.getLogger(__name__)

_TOOLS = [
    {
        "name": "get_existing_slots",
        "description": "Get already scheduled posts for the requested week to avoid conflicts.",
        "input_schema": {
            "type": "object",
            "properties": {
                "week_start": {"type": "string", "description": "Week start date YYYY-MM-DD (Monday)"},
            },
            "required": ["week_start"],
        },
    },
    {
        "name": "get_products",
        "description": "Get active products available to schedule.",
        "input_schema": {
            "type": "object",
            "properties": {
                "brand_id": {"type": "number"},
            },
            "required": ["brand_id"],
        },
    },
    {
        "name": "save_calendar_slots",
        "description": "Save the complete weekly schedule to the database. Pass the full array of slots.",
        "input_schema": {
            "type": "object",
            "properties": {
                "slots": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "product_id": {"type": "number"},
                            "caption_variant": {"type": "string"},
                            "scheduled_day": {"type": "string"},
                            "scheduled_date": {"type": "string", "description": "YYYY-MM-DD"},
                            "scheduled_time": {"type": "string", "description": "HH:MM"},
                            "channel": {"type": "string"},
                            "post_type": {"type": "string"},
                            "rationale": {"type": "string"},
                        },
                        "required": ["product_id", "scheduled_day", "scheduled_date", "scheduled_time"],
                    },
                }
            },
            "required": ["slots"],
        },
    },
]


class CalendarAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__(skill_name="calendar-planner", tools=_TOOLS)

    async def execute_tool(self, name: str, input: dict[str, Any]) -> str:
        ctx: CampaignContext = self._current_context  # type: ignore[assignment]
        brand_id: int = ctx.brand["id"]

        if name == "get_existing_slots":
            week_start_str: str = input["week_start"]
            try:
                week_start = date.fromisoformat(week_start_str)
            except ValueError:
                week_start = date.today()
            week_end = week_start + timedelta(days=6)

            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(CalendarSlot).where(
                        CalendarSlot.brand_id == brand_id,
                        CalendarSlot.scheduled_date >= week_start,
                        CalendarSlot.scheduled_date <= week_end,
                    )
                )
                slots = result.scalars().all()
            return json.dumps([
                {
                    "id": s.id,
                    "scheduled_day": s.scheduled_day,
                    "scheduled_date": str(s.scheduled_date),
                    "scheduled_time": s.scheduled_time,
                    "channel": s.channel,
                    "product_id": s.product_id,
                    "caption_variant": s.caption_variant,
                    "post_type": s.post_type,
                }
                for s in slots
            ])

        if name == "get_products":
            q_brand_id = int(input.get("brand_id", brand_id))
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(Product).where(
                        Product.brand_id == q_brand_id,
                        Product.status == ProductStatus.active,
                    )
                )
                products = result.scalars().all()
            return json.dumps([
                {
                    "id": p.id,
                    "name": p.name,
                    "color": p.color,
                    "post_goal": p.post_goal.value,
                    "price": str(p.price) if p.price else None,
                }
                for p in products
            ])

        if name == "save_calendar_slots":
            slots_data: list[dict] = input.get("slots", [])
            saved = 0
            async with AsyncSessionLocal() as session:
                for s in slots_data:
                    try:
                        slot = CalendarSlot(
                            brand_id=brand_id,
                            product_id=int(s["product_id"]),
                            campaign_id=ctx.campaign_id,
                            caption_variant=s.get("caption_variant"),
                            scheduled_day=s.get("scheduled_day", ""),
                            scheduled_date=date.fromisoformat(s["scheduled_date"]),
                            scheduled_time=s.get("scheduled_time", "19:00"),
                            channel=s.get("channel", "instagram_feed"),
                            post_type=s.get("post_type", ctx.post_goal),
                            rationale=s.get("rationale"),
                        )
                        session.add(slot)
                        saved += 1
                    except Exception as e:
                        logger.warning("Skipping invalid slot %s: %s", s, e)
                await session.commit()
            return json.dumps({"success": True, "slots_saved": saved})

        return json.dumps({"error": f"Unknown tool: {name}"})
