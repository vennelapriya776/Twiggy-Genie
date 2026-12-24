from pydantic import BaseModel, Field


class RestaurantSearchRequest(BaseModel):
    city: str = Field(min_length=2, max_length=100)
    cuisine: str | None = None

    diet: str | None = None
    allergens: list[str] = Field(default_factory=list)

    max_budget: float | None = Field(default=None, gt=0)
    min_rating: float = Field(default=0, ge=0, le=5)

    user_latitude: float | None = None
    user_longitude: float | None = None

    max_delivery_minutes: int | None = Field(
        default=None,
        gt=0
    )


class RestaurantResponse(BaseModel):
    id: str
    name: str
    city: str
    cuisine: str
    rating: float
    price_band: int
    is_open: bool

    estimated_delivery_minutes: int | None = None
    matching_dishes_count: int = 0


class RestaurantSearchResponse(BaseModel):
    total: int
    restaurants: list[RestaurantResponse]