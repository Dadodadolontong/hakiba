from pydantic import BaseModel
from decimal import Decimal
from app.models.product import PostGoal, ProductStatus
import datetime


class ProductBase(BaseModel):
    name: str
    color: str | None = None
    material: str | None = None
    price: Decimal | None = None
    notes: str | None = None
    photo_url: str | None = None
    post_goal: PostGoal = PostGoal.awareness
    status: ProductStatus = ProductStatus.active


class ProductCreate(ProductBase):
    pass


class ProductUpdate(BaseModel):
    name: str | None = None
    color: str | None = None
    material: str | None = None
    price: Decimal | None = None
    notes: str | None = None
    photo_url: str | None = None
    post_goal: PostGoal | None = None
    status: ProductStatus | None = None


class ProductResponse(ProductBase):
    id: int
    brand_id: int
    created_at: datetime.datetime
    updated_at: datetime.datetime

    model_config = {"from_attributes": True}
