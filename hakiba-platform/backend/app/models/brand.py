from sqlalchemy import String, Text, JSON, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base
import datetime


class Brand(Base):
    __tablename__ = "brands"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    handle: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    tone: Mapped[str | None] = mapped_column(String(255), nullable=True)
    voice_config: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    target_audience: Mapped[str | None] = mapped_column(Text, nullable=True)
    language_mix: Mapped[str | None] = mapped_column(String(100), nullable=True)
    competitor_handles: Mapped[list | None] = mapped_column(JSON, nullable=True)
    monitored_hashtags: Mapped[list | None] = mapped_column(JSON, nullable=True)
    canva_brand_kit_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    products: Mapped[list["Product"]] = relationship("Product", back_populates="brand", lazy="select")
    campaigns: Mapped[list["Campaign"]] = relationship("Campaign", back_populates="brand", lazy="select")
    contents: Mapped[list["GeneratedContent"]] = relationship("GeneratedContent", back_populates="brand", lazy="select")
