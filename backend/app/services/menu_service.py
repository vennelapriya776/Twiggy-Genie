
from sqlalchemy.orm import Session

from app.models import Restaurant, Dish
from app.services.restaurant_service import (
    is_diet_compatible,
    is_allergen_compatible,
)


def get_restaurant_menu(
    db: Session,
    restaurant_id: str,
    diet: str,
    allergens: list[str],
):
    restaurant = (
        db.query(Restaurant)
        .filter(Restaurant.id == restaurant_id)
        .first()
    )

    if restaurant is None:
        return None

    dishes = (
        db.query(Dish)
        .filter(Dish.restaurant_id == restaurant_id)
        .order_by(Dish.name.asc())
        .all()
    )

    safe_dishes = [
        dish
        for dish in dishes
        if is_diet_compatible(dish, diet)
        and is_allergen_compatible(dish, allergens)
    ]

    serialized_dishes = [
        {
            "id": dish.id,
            "restaurant_id": dish.restaurant_id,
            "name": dish.name,
            "veg_type": dish.veg_type,
            "jain_friendly": dish.jain_friendly,
            "spice_level": dish.spice_level,
            "allergens": dish.allergens or [],
            "price": dish.price,
            "prep_minutes": dish.prep_minutes,
            "rating": dish.rating,
        }
        for dish in safe_dishes
    ]

    return {
        "restaurant_id": restaurant.id,
        "restaurant_name": restaurant.name,
        "total_dishes": len(serialized_dishes),
        "dishes": serialized_dishes,
    }
