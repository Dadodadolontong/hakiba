from sqlalchemy import String, Text, ForeignKey, DateTime, Enum as SAEnum, JSON, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base
import datetime
import enum


class CampaignStatus(str, enum.Enum):
    generating = "generating"
    ready = "ready"
    approved = "approved"
    posted = "posted"


class Campaign(Base):
    __tablename__ = "campaigns"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    brand_id: Mapped[int] = mapped_column(ForeignKey("brands.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    post_goal: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[CampaignStatus] = mapped_column(SAEnum(CampaignStatus), nullable=False, default=CampaignStatus.generating)
    override_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    context_snapshot: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    approved_at: Mapped[datetime.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    posted_at: Mapped[datetime.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    brand: Mapped["Brand"] = relationship("Brand", back_populates="campaigns")
    product: Mapped["Product"] = relationship("Product", back_populates="campaigns")
    contents: Mapped[list["GeneratedContent"]] = relationship(
        "GeneratedContent", foreign_keys="GeneratedContent.campaign_id", lazy="select"
    )
