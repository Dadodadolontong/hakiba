from sqlalchemy import String, Text, ForeignKey, DateTime, Enum as SAEnum, JSON, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base
import datetime
import enum


class ContentType(str, enum.Enum):
    caption = "caption"
    calendar = "calendar"
    website_copy = "website_copy"


class ContentChannel(str, enum.Enum):
    instagram = "instagram"
    website = "website"


class ContentStatus(str, enum.Enum):
    draft = "draft"
    approved = "approved"
    exported = "exported"
    posted = "posted"


class GeneratedContent(Base):
    __tablename__ = "generated_contents"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    brand_id: Mapped[int] = mapped_column(ForeignKey("brands.id", ondelete="CASCADE"), nullable=False, index=True)
    campaign_id: Mapped[int | None] = mapped_column(ForeignKey("campaigns.id", ondelete="SET NULL"), nullable=True, index=True)
    product_id: Mapped[int | None] = mapped_column(ForeignKey("products.id", ondelete="SET NULL"), nullable=True, index=True)
    content_type: Mapped[ContentType] = mapped_column(SAEnum(ContentType), nullable=False)
    channel: Mapped[ContentChannel] = mapped_column(SAEnum(ContentChannel), nullable=False, default=ContentChannel.instagram)
    variant: Mapped[str | None] = mapped_column(String(10), nullable=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[ContentStatus] = mapped_column(SAEnum(ContentStatus), nullable=False, default=ContentStatus.draft)
    skill_used: Mapped[str | None] = mapped_column(String(255), nullable=True)
    improvement_suggestions: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    brand: Mapped["Brand"] = relationship("Brand", back_populates="contents")
