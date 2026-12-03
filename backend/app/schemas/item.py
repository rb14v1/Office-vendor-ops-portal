from pydantic import BaseModel, Field

from app.models.constants import ItemCategory
from app.schemas.common import ItemName, UnitName


class ItemIn(BaseModel):
    name: ItemName
    category: ItemCategory
    unit: UnitName
    current_stock: int = Field(ge=0, le=1_000_000)
    min_threshold: int = Field(ge=0, le=1_000_000)
    unit_cost_inr: float = Field(gt=0, le=1_000_000)
    vendor_id: str = Field(min_length=1)


class ItemUpdate(BaseModel):
    name: ItemName | None = None
    category: ItemCategory | None = None
    unit: UnitName | None = None
    current_stock: int | None = Field(default=None, ge=0, le=1_000_000)
    min_threshold: int | None = Field(default=None, ge=0, le=1_000_000)
    unit_cost_inr: float | None = Field(default=None, gt=0, le=1_000_000)
    vendor_id: str | None = None


class RestockRequestIn(BaseModel):
    quantity: int = Field(gt=0, le=10_000)
