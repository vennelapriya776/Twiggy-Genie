
from math import asin, ceil, cos, radians, sin, sqrt

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models import Restaurant, Dish


AVERAGE_DELIVERY_SPEED_KMPH = 20
MINIMUM_TRAVEL_MINUTES = 5

SUPPORTED_DIETS = {
    "veg",
    "eggetarian",
    "nonveg",
    "jain",
}


def calculate_distance_km(
    latitude1: float,
    longitude1: float,
    latitude2: float,
    longitude2: float,
) -> float:
    """Calculate geographic distance using the Haversine formula."""

    lat1 = radians(latitude1)
    lon1 = radians(longitude1)
    lat2 = radians(latitude2)
    lon2 = radians(longitude2)

    delta_lat = lat2 - lat1
    delta_lon = lon2 - lon1

    a = (
        sin(delta_lat / 2) ** 2
        + cos(lat1) * cos(lat2) * sin(delta_lon / 2) ** 2
    )

    return 6371 * 2 * asin(sqrt(a))


def calculate_delivery_eta(
    restaurant: Restaurant,
    dish: Dish,
    user_latitude: float | None,
    user_longitude: float | None,
) -> int | None:
    """Estimate preparation plus distance-based delivery time."""

    if user_latitude is None or user_longitude is None:
        return None

    distance = calculate_distance_km(
        restaurant.lat,
        restaurant.lng,
        user_latitude,
        user_longitude,
    )

    travel_minutes = max(
        MINIMUM_TRAVEL_MINUTES,
        ceil(distance / AVERAGE_DELIVERY_SPEED_KMPH * 60),
    )

    return dish.prep_minutes + travel_minutes


def is_diet_compatible(
    dish: Dish,
    diet: str | None,
) -> bool:
    """Enforce the user's selected dietary preference."""

    if not diet:
        return True

    diet = diet.strip().lower()
    veg_type = (dish.veg_type or "").strip().lower()

    if diet not in SUPPORTED_DIETS:
        return False

    if diet == "veg":
        return veg_type == "veg"

    if diet == "eggetarian":
        return veg_type in {"veg", "egg"}

    if diet == "nonveg":
        return veg_type in {"veg", "egg", "nonveg"}

    if diet == "jain":
        return (
            veg_type == "veg"
            and dish.jain_friendly is True
        )

    return False


def normalize_allergen(value: str) -> str:
    """Normalize allergen labels for consistent comparisons."""

    return value.strip().lower().replace("-", "_").replace(" ", "_")


def is_allergen_compatible(
    dish: Dish,
    restricted_allergens: list[str] | None,
) -> bool:
    """
    Enforce declared allergen restrictions.

    Missing or empty allergen information is considered unknown,
    not proof that the dish is allergen-free.
    """

    if not restricted_allergens:
        return True

    raw_allergens = dish.allergens

    if not isinstance(raw_allergens, list) or not raw_allergens:
        return False

    dish_allergens = {
        normalize_allergen(str(item))
        for item in raw_allergens
        if str(item).strip()
    }

    user_allergens = {
        normalize_allergen(item)
        for item in restricted_allergens
        if item and item.strip()
    }

    if not dish_allergens:
        return False

    return not dish_allergens.intersection(user_allergens)


def search_restaurants(
    db: Session,
    city: str,
    cuisine: str | None = None,
    diet: str | None = None,
    allergens: list[str] | None = None,
    max_budget: float | None = None,
    min_rating: float = 0,
    user_latitude: float | None = None,
    user_longitude: float | None = None,
    max_delivery_minutes: int | None = None,
):
    """Find restaurants with dishes matching the user's constraints."""

    restricted_allergens = allergens or []

    query = db.query(Restaurant).filter(
        Restaurant.city.ilike(city.strip()),
        Restaurant.is_open.is_(True),
        Restaurant.rating >= min_rating,
    )

    if cuisine:
        term = f"%{cuisine.strip()}%"
        query = query.filter(or_(
            Restaurant.cuisine.ilike(term),
            Restaurant.id.in_(
                db.query(Dish.restaurant_id).filter(Dish.name.ilike(term))
            ),
        ))

    restaurants = query.order_by(
        Restaurant.rating.desc()
    ).all()

    results = []

    for restaurant in restaurants:
        dishes_query = db.query(Dish).filter(
            Dish.restaurant_id == restaurant.id
        )

        if max_budget is not None:
            dishes_query = dishes_query.filter(
                Dish.price <= max_budget
            )

        dishes = dishes_query.all()

        matching_dishes = [
            dish
            for dish in dishes
            if is_diet_compatible(dish, diet)
            and is_allergen_compatible(
                dish,
                restricted_allergens,
            )
        ]

        if not matching_dishes:
            continue

        estimated_etas = [
            calculate_delivery_eta(
                restaurant,
                dish,
                user_latitude,
                user_longitude,
            )
            for dish in matching_dishes
        ]

        known_etas = [
            eta for eta in estimated_etas
            if eta is not None
        ]

        estimated_eta = (
            min(known_etas) if known_etas else None
        )

        if (
            max_delivery_minutes is not None
            and (
                estimated_eta is None
                or estimated_eta > max_delivery_minutes
            )
        ):
            continue

        results.append({
            "id": restaurant.id,
            "name": restaurant.name,
            "city": restaurant.city,
            "cuisine": restaurant.cuisine,
            "rating": restaurant.rating,
            "price_band": restaurant.price_band,
            "is_open": restaurant.is_open,
            "estimated_delivery_minutes": estimated_eta,
            "matching_dishes_count": len(matching_dishes),
        })

    return results
