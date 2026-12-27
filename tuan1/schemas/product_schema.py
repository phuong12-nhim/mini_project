from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Price = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)]
Sku = Annotated[str, Field(min_length=1, max_length=100)]
Label = Annotated[str, Field(min_length=1, max_length=255)]
Stock = Annotated[int, Field(ge=0, le=2147483647)]
Status = Literal["active", "inactive", "archived"]


class ProductFields(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    description: str | None = None
    category_id: int | None = Field(None, gt=0)
    attributes: dict | None = None
    image_url: str | None = Field(None, max_length=1024)


class ProductCreate(ProductFields):
    sku: Sku
    name: Label
    slug: Label
    price: Price
    stock: Stock = 0
    status: Status = "active"
    cost_price: Price | None = None


class ProductUpdate(ProductFields):
    sku: Sku | None = None
    name: Label | None = None
    slug: Label | None = None
    price: Price | None = None
    stock: Stock | None = None
    status: Status | None = None
    cost_price: Price | None = None

    @model_validator(mode="after")
    def check_required(self):
        if not self.model_fields_set:
            raise ValueError("Empty update")
        for field in self.model_fields_set & {"sku", "name", "slug", "price", "stock", "status"}:
            if getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self


class ProductRead(ProductFields):
    model_config = ConfigDict(from_attributes=True)
    id: int
    sku: str
    name: str
    slug: str
    price: Decimal
    stock: int
    status: Status
    created_at: datetime
    updated_at: datetime
