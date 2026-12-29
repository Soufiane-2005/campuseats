import httpx
import pytest
from sqlalchemy import func, select

from app import catalog
from app.db import SessionLocal
from app.models import Order

MENU = [
    {"id": 1, "name": "Chicken sandwich", "price_centimes": 2500, "available": True},
    {"id": 2, "name": "Orange juice", "price_centimes": 1200, "available": False},
    {"id": 3, "name": "Water", "price_centimes": 500, "available": True},
]
USER = {"X-User-Id": "7"}


@pytest.fixture(autouse=True)
def fake_catalog(monkeypatch):
    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/restaurants/1/menu":
            return httpx.Response(200, json=MENU)
        error = {"code": "RESTAURANT_NOT_FOUND", "message": "Restaurant not found"}
        return httpx.Response(404, json={"error": error})

    monkeypatch.setattr(catalog, "transport", httpx.MockTransport(handle))


def order_count() -> int:
    with SessionLocal() as db:
        return db.scalar(select(func.count()).select_from(Order))


def body(*items, restaurant_id=1):
    return {"restaurant_id": restaurant_id, "items": list(items)}


def test_create_order_uses_catalog_prices_and_user(client):
    payload = body(
        {"menu_item_id": 1, "quantity": 2, "price_centimes": 1},
        {"menu_item_id": 3, "quantity": 3},
    )
    response = client.post("/orders", json=payload, headers=USER)

    assert response.status_code == 201
    order = response.json()
    assert order["status"] == "created"
    assert [i["price_centimes"] for i in order["items"]] == [2500, 500]
    assert order["total_centimes"] == 6500
    with SessionLocal() as db:
        assert db.get(Order, order["id"]).user_id == "7"


@pytest.mark.parametrize(
    ("payload", "status", "code"),
    [
        (body({"menu_item_id": 1, "quantity": 1}, restaurant_id=9), 404, "RESTAURANT_NOT_FOUND"),
        (body({"menu_item_id": 99, "quantity": 1}), 404, "MENU_ITEM_NOT_FOUND"),
        (body({"menu_item_id": 2, "quantity": 1}), 409, "ITEM_UNAVAILABLE"),
        (body(), 422, "VALIDATION_ERROR"),
        (body({"menu_item_id": 1, "quantity": 0}), 422, "VALIDATION_ERROR"),
        (body({"menu_item_id": 1, "quantity": -2}), 422, "VALIDATION_ERROR"),
    ],
)
def test_rejected_orders_are_not_saved(client, payload, status, code):
    response = client.post("/orders", json=payload, headers=USER)

    assert response.status_code == status
    assert response.json()["error"]["code"] == code
    assert order_count() == 0


def refuse(request: httpx.Request) -> httpx.Response:
    raise httpx.ConnectError("down", request=request)


@pytest.mark.parametrize("handler", [refuse, lambda request: httpx.Response(500)])
def test_catalog_unavailable(client, monkeypatch, handler):
    monkeypatch.setattr(catalog, "transport", httpx.MockTransport(handler))

    response = client.post("/orders", json=body({"menu_item_id": 1, "quantity": 1}), headers=USER)

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "CATALOG_UNAVAILABLE"
    assert order_count() == 0
