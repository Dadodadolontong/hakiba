import json
import logging
from typing import Any

from app.agents.base_agent import BaseAgent
from app.context import CampaignContext
from app.database import AsyncSessionLocal
from app.models.graphic import Graphic

logger = logging.getLogger(__name__)

_TOOLS = [
    {
        "name": "save_image_prompt",
        "description": "Save the image creative brief for one caption variant to the graphics table.",
        "input_schema": {
            "type": "object",
            "properties": {
                "campaign_id":      {"type": "number"},
                "product_id":       {"type": "number"},
                "caption_variant":  {"type": "string", "description": "A, B, or C"},
                "image_prompt":     {"type": "string", "description": "Full creative brief text"},
                "prompt_style":     {"type": "string", "description": "lifestyle | product | aspirational"},
                "format":           {"type": "string", "description": "feed_portrait | feed_square | story"},
            },
            "required": ["campaign_id", "product_id", "caption_variant", "image_prompt", "prompt_style", "format"],
        },
    },
]


class GraphicPromptAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__(skill_name="graphic-prompt", tools=_TOOLS)
        self.last_graphic_id: int | None = None

    async def execute_tool(self, name: str, input: dict[str, Any]) -> str:
        if name != "save_image_prompt":
            return json.dumps({"error": f"Unknown tool: {name}"})

        ctx: CampaignContext = self._current_context  # type: ignore[assignment]
        brand_id: int = ctx.brand["id"]
        campaign_id: int = ctx.campaign_id or int(input.get("campaign_id", 1))
        product_id: int = int(input["product_id"])
        caption_variant: str = input["caption_variant"]
        image_prompt: str = input["image_prompt"]
        prompt_style: str = input.get("prompt_style", "product")
        fmt: str = input.get("format", "feed_portrait")

        try:
            async with AsyncSessionLocal() as session:
                graphic = Graphic(
                    brand_id=brand_id,
                    product_id=product_id,
                    campaign_id=campaign_id,
                    caption_variant=caption_variant,
                    image_prompt=image_prompt,
                    prompt_style=prompt_style,
                    format=fmt,
                    engine="prompt_only",
                    status="prompt_ready",
                )
                session.add(graphic)
                await session.flush()
                self.last_graphic_id = graphic.id
                await session.commit()
            return json.dumps({"success": True, "graphic_id": self.last_graphic_id})
        except Exception as e:
            logger.error("save_image_prompt DB error: %s", e)
            return json.dumps({"success": False, "error": str(e)})
