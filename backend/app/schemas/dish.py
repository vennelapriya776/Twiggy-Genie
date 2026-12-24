from pydantic import BaseModel


class DishResponse(BaseModel):
    id: str
    restaurant_id: str
    name: str
    veg_type: str
    jain_friendly: bool
    spice_level: int
    allergens: list[str]
    price: float
    prep_minutes: int
    rating: float


class RestaurantMenuResponse(BaseModel):
    restaurant_id: str
    restaurant_name: str
    total_dishes: int
    dishes: list[DishResponse]