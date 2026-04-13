import json
from typing import Any

from app.agents.base_agent import BaseAgent
from app.context import CampaignContext
from app.database import AsyncSessionLocal
from app.models.content import GeneratedContent, ContentType, ContentChannel, ContentStatus

_TOOLS = [
    {
        "name": "save_copy",
        "description": "Save the generated website copy to the database.",
        "input_schema": {
            "type": "object",
            "properties": {
                "section": {
                    "type": "string",
                    "enum": ["hero", "product", "about"],
                    "description": "Which section this copy is for",
                },
                "content": {
                    "type": "object",
                    "description": "Structured copy output (keys depend on section)",
                },
            },
            "required": ["section", "content"],
        },
    },
]


class WebsiteCopyAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__(skill_name="website-copy", tools=_TOOLS)
        self._saved_content_id: int | None = None

    async def execute_tool(self, name: str, input: dict[str, Any]) -> str:
        if name != "save_copy":
            return json.dumps({"error": f"Unknown tool: {name}"})

        ctx: CampaignContext = self._current_context  # type: ignore[assignment]
        brand_id: int = ctx.brand["id"]
        product_id: int | None = ctx.product["id"] if ctx.product else None
        campaign_id: int | None = ctx.campaign_id

        section: str = input["section"]
        content: dict = input["content"]

        async with AsyncSessionLocal() as session:
            row = GeneratedContent(
                brand_id=brand_id,
                product_id=product_id,
                campaign_id=campaign_id,
                content_type=ContentType.website_copy,
                channel=ContentChannel.website,
                variant=section,
                content=json.dumps(content, ensure_ascii=False),
                status=ContentStatus.draft,
                skill_used=self.skill_name,
            )
            session.add(row)
            await session.flush()
            self._saved_content_id = row.id
            await session.commit()

        return json.dumps({"success": True, "content_id": self._saved_content_id, "section": section})
