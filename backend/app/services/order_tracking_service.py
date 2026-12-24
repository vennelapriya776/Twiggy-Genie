
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import Order, User


def track_order(
    db: Session,
    user: User,
    order_id: int | None = None,
):
    query = db.query(Order).filter(Order.user_id == user.id)

    if order_id is not None:
        query = query.filter(Order.id == order_id)
        order = query.first()
    else:
        order = (
            query
            .order_by(Order.created_at.desc(), Order.id.desc())
            .first()
        )

    if not order:
        raise HTTPException(
            status_code=404,
            detail="No order was found for your account.",
        )

    return {
        "order_id": order.id,
        "status": order.status,
        "restaurant_id": order.restaurant_id,
        "total_amount": order.total_amount,
        "estimated_delivery_minutes": (
            order.estimated_delivery_minutes
        ),
        "created_at": (
            order.created_at.isoformat()
            if order.created_at
            else None
        ),
    }


def cancel_order(
    db: Session,
    user: User,
    order_id: int,
):
    order = (
        db.query(Order)
        .filter(
            Order.id == order_id,
            Order.user_id == user.id,
        )
        .with_for_update()
        .first()
    )

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found.",
        )

    if order.status == "CANCELLED":
        raise HTTPException(
            status_code=409,
            detail="This order has already been cancelled.",
        )

    if order.status in ("OUT_FOR_DELIVERY", "DELIVERED"):
        raise HTTPException(
            status_code=409,
            detail="This order can no longer be cancelled.",
        )

    if order.status not in ("PLACED", "ACCEPTED", "PREPARING"):
        raise HTTPException(
            status_code=409,
            detail="This order is not eligible for cancellation.",
        )

    order.status = "CANCELLED"

    db.commit()
    db.refresh(order)

    return {
        "order_id": order.id,
        "restaurant_id": order.restaurant_id,
        "status": order.status,
        "total_amount": order.total_amount,
        "delivery_address": order.delivery_address,
        "estimated_delivery_minutes": (
            order.estimated_delivery_minutes
        ),
    }
