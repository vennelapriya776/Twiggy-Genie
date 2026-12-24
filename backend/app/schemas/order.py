
from pydantic import BaseModel, Field


class OrderPreviewRequest(BaseModel):
    delivery_address: str = Field(min_length=5, max_length=500)
    delivery_latitude: float | None = None
    delivery_longitude: float | None = None
    high_value_approval_id: str | None = Field(
        default=None,
        min_length=20,
        max_length=100,
    )


class OrderPreviewResponse(BaseModel):
    confirmation_id: str
    cart_id: int
    restaurant_id: str
    restaurant_name: str
    items: list[dict]
    total_amount: float
    estimated_delivery_minutes: int | None
    delivery_address: str
    expires_in_seconds: int


class HighValueApprovalResponse(BaseModel):
    approval_id: str
    cart_id: int
    total_amount: float
    expires_in_seconds: int


class PlaceOrderRequest(BaseModel):
    confirmation_id: str = Field(min_length=20, max_length=100)


class OrderResponse(BaseModel):
    order_id: int
    restaurant_id: str
    status: str
    total_amount: float
    delivery_address: str
    estimated_delivery_minutes: int | None


class OrderTrackingResponse(BaseModel):
    order_id: int
    status: str
    restaurant_id: str
    estimated_delivery_minutes: int | None
    created_at: str | None = None
