from pydantic import BaseModel
from app.models.content import ContentType, ContentChannel, ContentStatus
import datetime


class ContentResponse(BaseModel):
    id: int
    brand_id: int
    campaign_id: int | None
    product_id: int | None
    content_type: ContentType
    channel: ContentChannel
    variant: str | None
    content: str
    status: ContentStatus
    skill_used: str | None
    improvement_suggestions: dict | None
    created_at: datetime.datetime
    updated_at: datetime.datetime

    model_config = {"from_attributes": True}
