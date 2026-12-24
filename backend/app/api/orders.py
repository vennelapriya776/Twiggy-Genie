from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.api.auth import get_current_user
from app.models import User

from app.schemas.order import (
    OrderPreviewRequest,
    OrderPreviewResponse,
    HighValueApprovalResponse,
    PlaceOrderRequest,
    OrderResponse,
    OrderTrackingResponse,
)

from app.services.order_service import (
    preview_order,
    place_order,
    approve_high_value_order,
)

from app.services.order_tracking_service import (
    track_order,
    cancel_order,
)

router = APIRouter(prefix="/api/orders", tags=["Orders"])


@router.post(
    "/high-value-approval",
    response_model=HighValueApprovalResponse,
)
def approve_high_value_order_endpoint(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return approve_high_value_order(db=db, user=current_user)


@router.post("/preview", response_model=OrderPreviewResponse)
def preview_order_endpoint(
    request: OrderPreviewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return preview_order(
        db=db,
        user=current_user,
        delivery_address=request.delivery_address,
        delivery_latitude=request.delivery_latitude,
        delivery_longitude=request.delivery_longitude,
        high_value_approval_id=request.high_value_approval_id,
    )


@router.post("/place", response_model=OrderResponse)
def place_order_endpoint(
    request: PlaceOrderRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return place_order(
        db=db,
        user=current_user,
        confirmation_id=request.confirmation_id,
    )


@router.get("/{order_id}/track", response_model=OrderTrackingResponse)
def track_order_endpoint(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return track_order(db=db, user=current_user, order_id=order_id)


@router.post("/{order_id}/cancel", response_model=OrderResponse)
def cancel_order_endpoint(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return cancel_order(db=db, user=current_user, order_id=order_id)