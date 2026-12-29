from datetime import UTC, datetime

from app.db import SessionLocal
from app.models import Order, OrderItem

MINE = {"X-User-Id": "7"}


def add_order(user_id: str, day: int) -> int:
    item = OrderItem(menu_item_id=1, name="Water", quantity=2, price_centimes=500)
    order = Order(
        user_id=user_id,
        restaurant_id=1,
        total_centimes=1000,
        created_at=datetime(2026, 1, day, tzinfo=UTC),
        items=[item],
    )
    with SessionLocal() as db:
        db.add(order)
        db.commit()
        return order.id


def test_history_lists_only_my_orders_newest_first(client):
    newer = add_order("7", day=2)
    older = add_order("7", day=1)
    add_order("8", day=3)

    response = client.get("/orders", headers=MINE)

    assert response.status_code == 200
    assert [o["id"] for o in response.json()] == [newer, older]
    assert set(response.json()[0]) == {"id", "status", "total_centimes", "created_at"}


def test_get_my_order_with_items(client):
    order_id = add_order("7", day=1)

    response = client.get(f"/orders/{order_id}", headers=MINE)

    assert response.status_code == 200
    assert response.json()["status"] == "created"
    assert response.json()["items"][0]["quantity"] == 2


def test_unknown_or_foreign_order_is_404(client):
    theirs = add_order("8", day=1)

    for order_id in (theirs, 999):
        response = client.get(f"/orders/{order_id}", headers=MINE)
        assert response.status_code == 404
        assert response.json()["error"]["code"] == "ORDER_NOT_FOUND"
