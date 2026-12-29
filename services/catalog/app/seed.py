"""Demo data for Docker. Loaded only when SEED_DEMO_DATA=true."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import MenuItem, Restaurant


def seed_demo_data(db: Session) -> None:
    """Add 1 restaurant and 2 menu items, unless a restaurant already exists."""
    if db.scalar(select(Restaurant.id).limit(1)) is not None:
        return
    restaurant = Restaurant(name="Campus Grill")
    db.add(restaurant)
    db.flush()
    db.add_all(
        [
            MenuItem(restaurant_id=restaurant.id, name="Chicken sandwich", price_centimes=2500),
            MenuItem(
                restaurant_id=restaurant.id,
                name="Orange juice",
                price_centimes=1200,
                available=False,
            ),
        ]
    )
    db.commit()
