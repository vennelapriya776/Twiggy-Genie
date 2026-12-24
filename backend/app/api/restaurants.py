from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.api.auth import get_current_user
from app.models.user import User
from app.schemas.restaurant import (
    RestaurantResponse,
    RestaurantSearchResponse,
)
from app.schemas.dish import RestaurantMenuResponse
from app.services.restaurant_service import search_restaurants
from app.services.menu_service import get_restaurant_menu


router = APIRouter(
    prefix="/api/restaurants",
    tags=["Restaurants"],
)


@router.get(
    "/search",
    response_model=RestaurantSearchResponse,
)
def find_restaurants(
    cuisine: str | None = None,
    max_budget: float | None = None,
    min_rating: float = 0,
    max_delivery_minutes: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    restaurants = search_restaurants(
        db=db,
        city=current_user.city,
        cuisine=cuisine,
        diet=current_user.diet,
        allergens=current_user.allergens,
        max_budget=max_budget,
        min_rating=min_rating,
        user_latitude=current_user.latitude,
        user_longitude=current_user.longitude,
        max_delivery_minutes=max_delivery_minutes,
    )

    return {
        "total": len(restaurants),
        "restaurants": restaurants,
    }


@router.get(
    "/{restaurant_id}/menu",
    response_model=RestaurantMenuResponse,
)
def restaurant_menu(
    restaurant_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    menu = get_restaurant_menu(
        db=db,
        restaurant_id=restaurant_id,
        diet=current_user.diet,
        allergens=current_user.allergens,
    )

    if menu is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Restaurant not found",
        )

    return menu