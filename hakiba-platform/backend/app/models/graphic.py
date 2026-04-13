from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text

from app.database import Base


class Graphic(Base):
    __tablename__ = "graphics"

    id              = Column(Integer, primary_key=True, index=True)
    brand_id        = Column(Integer, ForeignKey("brands.id"), nullable=False, index=True)
    product_id      = Column(Integer, ForeignKey("products.id"), nullable=True)
    campaign_id     = Column(Integer, ForeignKey("campaigns.id"), nullable=True, index=True)
    caption_variant = Column(String(10))
    image_prompt    = Column(Text)
    prompt_style    = Column(String(50))
    format          = Column(String(30), default="feed_portrait")
    upload_url      = Column(String(500), nullable=True)
    upload_filename = Column(String(200), nullable=True)
    engine          = Column(String(30), default="prompt_only")
    status          = Column(String(20), default="prompt_ready")
    created_at      = Column(DateTime, default=datetime.utcnow)
    updated_at      = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
