"""HTTP routes for the order service."""

from typing import Annotated

from fastapi import APIRouter, Depends, Header
from sqlalchemy.orm import Session

from app import catalog
from app.db import get_db
from app.errors import ApiError
from app.models import Order, OrderItem
from app.schemas import OrderIn, OrderOut

router = APIRouter(prefix="/orders")


@router.post(
    "",
    status_code=201,
    response_model=OrderOut,
    summary="Create an order",
    description="Creates an order for the X-User-Id user. Prices are read from the catalog.",
)
def create_order(
    body: OrderIn,
    db: Annotated[Session, Depends(get_db)],
    x_user_id: Annotated[str | None, Header(max_length=64)] = None,
):
    if not x_user_id:
        raise ApiError(401, "UNAUTHORIZED", "A logged-in user is required")

    menu = catalog.get_menu(body.restaurant_id)
    lines = []
    for wanted in body.items:
        item = menu.get(wanted.menu_item_id)
        if item is None:
            raise ApiError(404, "MENU_ITEM_NOT_FOUND", "Item is not on this restaurant's menu")
        if not item.available:
            raise ApiError(409, "ITEM_UNAVAILABLE", f"{item.name} is not available")
        lines.append(
            OrderItem(
                menu_item_id=item.id,
                name=item.name,
                quantity=wanted.quantity,
                price_centimes=item.price_centimes,
            )
        )

    order = Order(
        user_id=x_user_id,
        restaurant_id=body.restaurant_id,
        items=lines,
        total_centimes=sum(line.price_centimes * line.quantity for line in lines),
    )
    db.add(order)
    db.commit()
    return order
