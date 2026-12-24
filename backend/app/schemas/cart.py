from pydantic import BaseModel, Field


class AddToCartRequest(BaseModel):
    restaurant_id: str = Field(min_length=1, max_length=10)
    dish_id: str = Field(min_length=1, max_length=10)
    quantity: int = Field(default=1, ge=1, le=20)


class UpdateCartItemRequest(BaseModel):
    quantity: int = Field(ge=1, le=20)


class CartItemResponse(BaseModel):
    dish_id: str
    dish_name: str
    quantity: int
    unit_price: float
    subtotal: float


class CartResponse(BaseModel):
    cart_id: int
    restaurant_id: str
    restaurant_name: str
    status: str
    items: list[CartItemResponse]
    total_amount: float