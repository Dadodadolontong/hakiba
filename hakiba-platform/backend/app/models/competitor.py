from sqlalchemy import String, Text, ForeignKey, DateTime, Date, JSON, func
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base
import datetime


class CompetitorSnapshot(Base):
    __tablename__ = "competitor_snapshots"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    brand_id: Mapped[int] = mapped_column(ForeignKey("brands.id", ondelete="CASCADE"), nullable=False, index=True)
    competitor_handle: Mapped[str] = mapped_column(String(100), nullable=False)
    snapshot_date: Mapped[datetime.date] = mapped_column(Date, nullable=False)
    raw_data: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    trend_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
