from sqlalchemy import String, Text, ForeignKey, DateTime, Date, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base
import datetime


class CalendarSlot(Base):
    __tablename__ = "calendar_slots"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    brand_id: Mapped[int] = mapped_column(ForeignKey("brands.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    campaign_id: Mapped[int | None] = mapped_column(ForeignKey("campaigns.id", ondelete="SET NULL"), nullable=True, index=True)
    caption_variant: Mapped[str | None] = mapped_column(String(10), nullable=True)
    scheduled_day: Mapped[str] = mapped_column(String(20), nullable=False)   # Monday, Tuesday…
    scheduled_date: Mapped[datetime.date] = mapped_column(Date, nullable=False)
    scheduled_time: Mapped[str] = mapped_column(String(10), nullable=False)  # "19:00"
    channel: Mapped[str] = mapped_column(String(50), nullable=False, default="instagram_feed")
    post_type: Mapped[str] = mapped_column(String(50), nullable=False, default="sell")
    rationale: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="scheduled")
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
