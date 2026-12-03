from pydantic import BaseModel, Field

from app.models.constants import ItemCategory


class ItemIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    category: ItemCategory
    unit: str = Field(default="unit", min_length=1, max_length=20)
    current_stock: int = Field(ge=0, le=1_000_000)
    min_threshold: int = Field(ge=0, le=1_000_000)
    unit_cost_inr: float = Field(gt=0, le=1_000_000)
    vendor_id: str


class ItemUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    category: ItemCategory | None = None
    unit: str | None = Field(default=None, min_length=1, max_length=20)
    current_stock: int | None = Field(default=None, ge=0, le=1_000_000)
    min_threshold: int | None = Field(default=None, ge=0, le=1_000_000)
    unit_cost_inr: float | None = Field(default=None, gt=0, le=1_000_000)
    vendor_id: str | None = None


class RestockRequestIn(BaseModel):
    quantity: int = Field(gt=0, le=10_000)
