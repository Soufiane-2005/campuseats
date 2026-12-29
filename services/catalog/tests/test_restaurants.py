from app.db import SessionLocal
from app.models import MenuItem, Restaurant
from app.seed import seed_demo_data


def add_restaurant(name="Campus Grill", items=()):
    with SessionLocal() as db:
        restaurant = Restaurant(name=name)
        db.add(restaurant)
        db.flush()
        for item in items:
            db.add(MenuItem(restaurant_id=restaurant.id, **item))
        db.commit()
        return restaurant.id


def test_list_restaurants_empty(client):
    response = client.get("/restaurants")
    assert response.status_code == 200
    assert response.json() == []


def test_list_restaurants(client):
    first = add_restaurant("Campus Grill")
    second = add_restaurant("Green Bowl")

    response = client.get("/restaurants")

    assert response.status_code == 200
    assert response.json() == [
        {"id": first, "name": "Campus Grill"},
        {"id": second, "name": "Green Bowl"},
    ]


def test_menu_includes_unavailable_items(client):
    restaurant_id = add_restaurant(
        items=[
            {"name": "Burger", "price_centimes": 3500, "available": True},
            {"name": "Fries", "price_centimes": 1250, "available": False},
        ]
    )
    add_restaurant("Other", items=[{"name": "Soup", "price_centimes": 2000}])

    response = client.get(f"/restaurants/{restaurant_id}/menu")

    assert response.status_code == 200
    items = response.json()
    assert [(i["name"], i["price_centimes"], i["available"]) for i in items] == [
        ("Burger", 3500, True),
        ("Fries", 1250, False),
    ]
    assert all(set(i) == {"id", "name", "price_centimes", "available"} for i in items)
    assert all(type(i["price_centimes"]) is int for i in items)


def test_menu_empty(client):
    restaurant_id = add_restaurant()
    response = client.get(f"/restaurants/{restaurant_id}/menu")
    assert response.status_code == 200
    assert response.json() == []


def test_menu_unknown_restaurant(client):
    for restaurant_id in (999, 99999999999999999999):
        response = client.get(f"/restaurants/{restaurant_id}/menu")
        assert response.status_code == 404
        assert response.json()["error"]["code"] == "RESTAURANT_NOT_FOUND"


def test_seed_loads_demo_data_once(client):
    with SessionLocal() as db:
        seed_demo_data(db)
        seed_demo_data(db)

    restaurants = client.get("/restaurants").json()
    assert len(restaurants) == 1
    menu = client.get(f"/restaurants/{restaurants[0]['id']}/menu").json()
    assert len(menu) == 2
