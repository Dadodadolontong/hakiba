from sqlalchemy import String, Text, ForeignKey, DateTime, Date, JSON, Enum as SAEnum, func
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base
import datetime
import enum


class ListeningSource(str, enum.Enum):
    own_posts = "own_posts"
    mentions = "mentions"
    hashtags = "hashtags"
    ugc = "ugc"


class ListeningSnapshot(Base):
    __tablename__ = "listening_snapshots"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    brand_id: Mapped[int] = mapped_column(ForeignKey("brands.id", ondelete="CASCADE"), nullable=False, index=True)
    snapshot_date: Mapped[datetime.date] = mapped_column(Date, nullable=False)
    source: Mapped[ListeningSource] = mapped_column(SAEnum(ListeningSource), nullable=False)
    raw_data: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    sentiment_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    top_questions: Mapped[list | None] = mapped_column(JSON, nullable=True)
    resonance_scores: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    ugc_items: Mapped[list | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
