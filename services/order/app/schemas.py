"""Request and response shapes for the order service."""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

# Largest value a Postgres INTEGER can hold.
Id = Annotated[int, Field(gt=0, le=2**31 - 1)]


class OrderItemIn(BaseModel):
    # Extra fields such as price_centimes are ignored: prices come from catalog.
    menu_item_id: Id
    quantity: int = Field(ge=1, le=100)


class OrderIn(BaseModel):
    restaurant_id: Id
    items: list[OrderItemIn] = Field(min_length=1, max_length=50)


class OrderItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    menu_item_id: int
    name: str
    quantity: int
    price_centimes: int


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: str
    items: list[OrderItemOut]
    total_centimes: int


class OrderSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: str
    total_centimes: int
    created_at: datetime
