import json
import logging
from pathlib import Path
from typing import Any

from app.agents.base_agent import BaseAgent
from app.config import settings
from app.context import CampaignContext
from app.database import AsyncSessionLocal
from app.models.graphic import Graphic, GraphicEngine, GraphicStatus, GraphicFormat
from app.tools import canva_tools, pillow_tools

logger = logging.getLogger(__name__)

_TOOLS = [
    {
        "name": "list_templates",
        "description": "List available Hakiba Canva templates.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "upload_product_image",
        "description": "Upload product photo to Canva asset library.",
        "input_schema": {
            "type": "object",
            "properties": {
                "image_url": {"type": "string"},
                "product_name": {"type": "string"},
            },
            "required": ["image_url", "product_name"],
        },
    },
    {
        "name": "create_graphic",
        "description": "Create a Canva design from template with filled data fields.",
        "input_schema": {
            "type": "object",
            "properties": {
                "template_id": {"type": "string"},
                "data_fields": {"type": "object"},
            },
            "required": ["template_id", "data_fields"],
        },
    },
    {
        "name": "export_graphic",
        "description": "Export Canva design to PNG file.",
        "input_schema": {
            "type": "object",
            "properties": {
                "design_id": {"type": "string"},
                "format": {"type": "string", "default": "png"},
            },
            "required": ["design_id"],
        },
    },
    {
        "name": "save_graphic",
        "description": "Save graphic record to database.",
        "input_schema": {
            "type": "object",
            "properties": {
                "campaign_id": {"type": "number"},
                "product_id": {"type": "number"},
                "caption_variant": {"type": "string"},
                "template_used": {"type": "string"},
                "export_url": {"type": "string"},
                "engine": {"type": "string"},
            },
            "required": ["product_id", "caption_variant", "export_url", "engine"],
        },
    },
    {
        "name": "pillow_fallback",
        "description": "Generate fallback graphic using Pillow compositor when Canva API is unavailable.",
        "input_schema": {
            "type": "object",
            "properties": {
                "template_name": {"type": "string"},
                "data_fields": {"type": "object"},
                "output_filename": {"type": "string"},
            },
            "required": ["template_name", "data_fields", "output_filename"],
        },
    },
]


class CanvaAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__(skill_name="canva-designer", tools=_TOOLS)
        self.access_token: str = settings.CANVA_ACCESS_TOKEN
        self.storage_path: str = settings.GRAPHIC_STORAGE_PATH
        self.last_graphic_id: int | None = None
        self._last_data_fields: dict = {}

    async def execute_tool(self, name: str, input: dict[str, Any]) -> str:
        ctx: CampaignContext = self._current_context  # type: ignore[assignment]

        if name == "list_templates":
            # Canva disabled — return Pillow fallback templates directly
            return json.dumps([
                {"id": "fallback", "title": "hakiba_feed_sell"},
                {"id": "fallback_awareness", "title": "hakiba_feed_awareness"},
                {"id": "fallback_story", "title": "hakiba_story_sell"},
            ])

        if name == "upload_product_image":
            # Canva disabled — skip upload, return no asset_id
            return json.dumps({"asset_id": None, "note": "Canva disabled"})

        if name == "create_graphic":
            # Canva disabled — store data_fields and signal Pillow fallback
            self._last_data_fields = input.get("data_fields", {})
            return json.dumps({"design_id": None, "use_fallback": True})

        if name == "export_graphic":
            # Canva disabled — go straight to Pillow
            design_id: str = input.get("design_id", "unknown")
            fname = f"fallback_{design_id}.png"
            out = str(Path(self.storage_path) / fname)
            Path(self.storage_path).mkdir(parents=True, exist_ok=True)
            path = await pillow_tools.pillow_fallback("hakiba_feed_sell", self._last_data_fields, out)
            return json.dumps({"path": path, "engine": "pillow_fallback"})

        if name == "save_graphic":
            brand_id: int = ctx.brand["id"]
            product_id: int = int(input["product_id"])
            # Always prefer the campaign_id set on the context (from orchestrator) over Claude's input
            campaign_id: int = ctx.campaign_id or int(input.get("campaign_id") or 1)
            caption_variant: str = input.get("caption_variant", "A")
            template_used: str = input.get("template_used", "unknown")
            export_url: str = input["export_url"]
            engine_str: str = input.get("engine", "pillow_fallback")
            engine = GraphicEngine.pillow_fallback if engine_str == "pillow_fallback" else GraphicEngine.canva

            try:
                async with AsyncSessionLocal() as session:
                    graphic = Graphic(
                        brand_id=brand_id,
                        product_id=product_id,
                        campaign_id=campaign_id,
                        caption_variant=caption_variant,
                        template_used=template_used,
                        export_url=export_url,
                        format=GraphicFormat.feed_1080,
                        engine=engine,
                        status=GraphicStatus.ready,
                    )
                    session.add(graphic)
                    await session.flush()
                    self.last_graphic_id = graphic.id
                    await session.commit()
                return json.dumps({"success": True, "graphic_id": self.last_graphic_id})
            except Exception as e:
                logger.error("save_graphic DB error: %s", e)
                return json.dumps({"success": False, "error": str(e)})

        if name == "pillow_fallback":
            template_name: str = input.get("template_name", "hakiba_feed_sell")
            data_fields_in: dict = input.get("data_fields", self._last_data_fields)
            output_filename: str = input.get("output_filename", "graphic.png")
            Path(self.storage_path).mkdir(parents=True, exist_ok=True)
            out_path = str(Path(self.storage_path) / output_filename)
            path = await pillow_tools.pillow_fallback(template_name, data_fields_in, out_path)
            return json.dumps({"path": path, "engine": "pillow_fallback"})

        return json.dumps({"error": f"Unknown tool: {name}"})
