"""HTTP routes for this service.

Put every route under the service's plural noun, e.g. prefix="/restaurants",
so the gateway can forward /api/restaurants/... here. Raise app.errors.ApiError
for errors, and give every route a summary and a description.
"""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.errors import ApiError
from app.models import MenuItem, Restaurant
from app.schemas import MenuItemOut, RestaurantOut

router = APIRouter(prefix="/restaurants")

Db = Annotated[Session, Depends(get_db)]

# Largest value a Postgres INTEGER id can hold.
MAX_ID = 2**31 - 1


@router.get(
    "",
    response_model=list[RestaurantOut],
    summary="List restaurants",
    description="Returns every restaurant, or an empty list when there are none.",
)
def list_restaurants(db: Db):
    return db.scalars(select(Restaurant).order_by(Restaurant.id)).all()


@router.get(
    "/{restaurant_id}/menu",
    response_model=list[MenuItemOut],
    summary="Get a restaurant's menu",
    description=(
        "Returns the restaurant's items, including unavailable ones. "
        "Prices are integer centimes. Returns 404 RESTAURANT_NOT_FOUND for an unknown id."
    ),
    responses={404: {"description": "RESTAURANT_NOT_FOUND"}},
)
def get_menu(restaurant_id: int, db: Db):
    if not 0 < restaurant_id <= MAX_ID or db.get(Restaurant, restaurant_id) is None:
        raise ApiError(404, "RESTAURANT_NOT_FOUND", "Restaurant not found")
    query = select(MenuItem).where(MenuItem.restaurant_id == restaurant_id).order_by(MenuItem.id)
    return db.scalars(query).all()
