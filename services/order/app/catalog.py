"""REST client for the catalog service, the only source of prices."""

import os

import httpx
from pydantic import BaseModel, TypeAdapter

from app.errors import ApiError

CATALOG_URL = os.environ.get("CATALOG_URL", "http://catalog:8002")

# Tests swap in an httpx.MockTransport.
transport: httpx.BaseTransport | None = None


class MenuItem(BaseModel):
    id: int
    name: str
    price_centimes: int
    available: bool


MENU = TypeAdapter(list[MenuItem])


def get_menu(restaurant_id: int) -> dict[int, MenuItem]:
    """Returns the restaurant's menu, keyed by item id."""
    unavailable = ApiError(503, "CATALOG_UNAVAILABLE", "The catalog service is unavailable")
    try:
        with httpx.Client(base_url=CATALOG_URL, transport=transport, timeout=5) as client:
            response = client.get(f"/restaurants/{restaurant_id}/menu")
        if response.status_code == 404:
            if response.json()["error"]["code"] == "RESTAURANT_NOT_FOUND":
                raise ApiError(404, "RESTAURANT_NOT_FOUND", "Restaurant not found")
            raise unavailable
        if response.status_code != 200:
            raise unavailable
        return {item.id: item for item in MENU.validate_json(response.content)}
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
        raise unavailable from exc
