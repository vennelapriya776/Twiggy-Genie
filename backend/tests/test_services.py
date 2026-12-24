from app.services.restaurant_service import (
    calculate_distance_km,
    calculate_delivery_eta,
    is_diet_compatible,
    is_allergen_compatible,
)


def test_distance_between_same_coordinates_is_zero():
    distance = calculate_distance_km(
        17.385,
        78.4867,
        17.385,
        78.4867,
    )

    assert distance == 0


def test_delivery_eta_includes_preparation_and_minimum_travel(
    db_session,
):
    from app.models import Restaurant, Dish

    restaurant = db_session.query(Restaurant).filter(
        Restaurant.id == "R001"
    ).first()

    dish = db_session.query(Dish).filter(
        Dish.id == "D0001"
    ).first()

    eta = calculate_delivery_eta(
        restaurant,
        dish,
        restaurant.lat,
        restaurant.lng,
    )

    assert eta == dish.prep_minutes + 5


def test_delivery_eta_is_none_without_user_coordinates(
    db_session,
):
    from app.models import Restaurant, Dish

    restaurant = db_session.query(Restaurant).filter(
        Restaurant.id == "R001"
    ).first()

    dish = db_session.query(Dish).filter(
        Dish.id == "D0001"
    ).first()

    eta = calculate_delivery_eta(
        restaurant,
        dish,
        None,
        None,
    )

    assert eta is None


def test_vegetarian_diet_rejects_nonveg(db_session):
    from app.models import Dish

    dish = db_session.query(Dish).filter(
        Dish.id == "D0004"
    ).first()

    assert is_diet_compatible(dish, "veg") is False


def test_jain_diet_requires_jain_friendly_dish(db_session):
    from app.models import Dish

    safe_dish = db_session.query(Dish).filter(
        Dish.id == "D0001"
    ).first()

    unsafe_dish = db_session.query(Dish).filter(
        Dish.id == "D0002"
    ).first()

    assert is_diet_compatible(safe_dish, "jain") is True
    assert is_diet_compatible(unsafe_dish, "jain") is False


def test_allergen_matching_is_case_and_format_insensitive(
    db_session,
):
    from app.models import Dish

    dish = db_session.query(Dish).filter(
        Dish.id == "D0002"
    ).first()

    assert is_allergen_compatible(
        dish,
        ["PEANUT"],
    ) is False


def test_unknown_allergen_data_is_rejected_for_restricted_user(
    db_session,
):
    from app.models import Dish

    dish = db_session.query(Dish).filter(
        Dish.id == "D0003"
    ).first()

    assert is_allergen_compatible(
        dish,
        ["peanut"],
    ) is False


def test_allergen_restrictions_do_not_block_unrelated_allergens(
    db_session,
):
    from app.models import Dish

    dish = db_session.query(Dish).filter(
        Dish.id == "D0001"
    ).first()

    assert is_allergen_compatible(
        dish,
        ["peanut"],
    ) is True
