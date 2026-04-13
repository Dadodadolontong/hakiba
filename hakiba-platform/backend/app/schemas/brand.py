from pydantic import BaseModel
from typing import Any
import datetime


class BrandBase(BaseModel):
    name: str
    handle: str
    tone: str | None = None
    voice_config: dict[str, Any] | None = None
    target_audience: str | None = None
    language_mix: str | None = None
    competitor_handles: list[str] | None = None
    monitored_hashtags: list[str] | None = None
    canva_brand_kit_id: str | None = None


class BrandCreate(BrandBase):
    pass


class BrandUpdate(BaseModel):
    name: str | None = None
    handle: str | None = None
    tone: str | None = None
    voice_config: dict[str, Any] | None = None
    target_audience: str | None = None
    language_mix: str | None = None
    competitor_handles: list[str] | None = None
    monitored_hashtags: list[str] | None = None
    canva_brand_kit_id: str | None = None


class BrandResponse(BrandBase):
    id: int
    created_at: datetime.datetime
    updated_at: datetime.datetime

    model_config = {"from_attributes": True}
