from dataclasses import dataclass, field
from typing import Any


@dataclass
class CampaignContext:
    brand: dict
    post_goal: str
    product: dict | None = None
    competitor_summary: str | None = None
    resonance_context: dict | None = None
    captions: list | None = None
    graphics: list | None = None
    calendar_slot: dict | None = None
    override_notes: str | None = None
    campaign_id: int | None = None   # set by orchestrator / routers that create a Campaign record


@dataclass
class AgentResult:
    success: bool
    output: dict
    turns_used: int
    skill_used: str
    error: str | None = None
