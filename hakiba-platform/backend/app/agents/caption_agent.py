import json
from typing import Any

from app.agents.base_agent import BaseAgent
from app.context import CampaignContext
from app.database import AsyncSessionLocal
from app.models.content import GeneratedContent, ContentType, ContentChannel, ContentStatus

SAVE_CONTENT_TOOL = {
    "name": "save_content",
    "description": (
        "Save the generated caption variants to the database. "
        "Call this once after all 3 variants are fully written. "
        "Do not call before all variants are complete."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "variant_a": {
                "type": "string",
                "description": "Full caption for Variant A — Lifestyle (hook + body + CTA + hashtags)",
            },
            "variant_b": {
                "type": "string",
                "description": "Full caption for Variant B — Product-forward (hook + body + CTA + hashtags)",
            },
            "variant_c": {
                "type": "string",
                "description": "Full caption for Variant C — Aspirational (hook + body + CTA + hashtags)",
            },
            "recommended": {
                "type": "string",
                "enum": ["A", "B", "C"],
                "description": "Which variant you recommend for this post goal",
            },
            "recommended_reason": {
                "type": "string",
                "description": "One sentence explaining why this variant best fits the post goal",
            },
        },
        "required": ["variant_a", "variant_b", "variant_c", "recommended", "recommended_reason"],
    },
}


class CaptionAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__(skill_name="caption-generator", tools=[SAVE_CONTENT_TOOL])
        self._saved_data: dict | None = None

    async def execute_tool(self, name: str, input: dict[str, Any]) -> str:
        if name != "save_content":
            return f"Unknown tool: {name}"

        context: CampaignContext = self._current_context  # type: ignore[assignment]
        brand_id: int = context.brand["id"]
        product_id: int | None = context.product["id"] if context.product else None
        campaign_id: int | None = context.campaign_id

        variants = {
            "A": input["variant_a"],
            "B": input["variant_b"],
            "C": input["variant_c"],
        }
        recommended = input["recommended"]
        recommended_reason = input["recommended_reason"]

        content_ids: dict[str, int] = {}

        async with AsyncSessionLocal() as session:
            for label, text in variants.items():
                row = GeneratedContent(
                    brand_id=brand_id,
                    product_id=product_id,
                    campaign_id=campaign_id,
                    content_type=ContentType.caption,
                    channel=ContentChannel.instagram,
                    variant=label,
                    content=text,
                    status=ContentStatus.draft,
                    skill_used=self.skill_name,
                    improvement_suggestions={
                        "recommended": recommended,
                        "recommended_reason": recommended_reason,
                    } if label == recommended else None,
                )
                session.add(row)
                await session.flush()
                content_ids[label] = row.id
            await session.commit()

        self._saved_data = {
            "variant_a": input["variant_a"],
            "variant_b": input["variant_b"],
            "variant_c": input["variant_c"],
            "recommended": recommended,
            "recommended_reason": recommended_reason,
            "content_ids": content_ids,
        }

        return json.dumps({"success": True, "content_ids": content_ids})
