"""HTTP routes for the order service."""

from typing import Annotated

from fastapi import APIRouter, Depends, Header
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import catalog
from app.db import get_db
from app.errors import ApiError
from app.models import Order, OrderItem
from app.schemas import OrderIn, OrderOut, OrderSummaryOut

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


def current_user(x_user_id: Annotated[str | None, Header(max_length=64)] = None) -> str:
    if not x_user_id:
        raise ApiError(401, "UNAUTHORIZED", "A logged-in user is required")
    return x_user_id


@router.get(
    "",
    response_model=list[OrderSummaryOut],
    summary="List my orders",
    description="Returns the X-User-Id user's orders, newest first.",
)
def list_orders(
    db: Annotated[Session, Depends(get_db)],
    user_id: Annotated[str, Depends(current_user)],
):
    query = (
        select(Order)
        .where(Order.user_id == user_id)
        .order_by(Order.created_at.desc(), Order.id.desc())
    )
    return db.scalars(query).all()


@router.get(
    "/{order_id}",
    response_model=OrderOut,
    summary="Get one of my orders",
    description="Returns the order with its status and items, or 404 ORDER_NOT_FOUND.",
    responses={404: {"description": "ORDER_NOT_FOUND"}},
)
def get_order(
    order_id: int,
    db: Annotated[Session, Depends(get_db)],
    user_id: Annotated[str, Depends(current_user)],
):
    order = db.get(Order, order_id) if 0 < order_id < 2**31 else None
    if order is None or order.user_id != user_id:
        raise ApiError(404, "ORDER_NOT_FOUND", "Order not found")
    return order
