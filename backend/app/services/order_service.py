
import hashlib
import json
import uuid

from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import (
    Cart,
    CartItem,
    Restaurant,
    Dish,
    Order,
    OrderConfirmation,
    HighValueApproval,
    User,
)

from app.services.cart_service import get_active_cart
from app.services.restaurant_service import (
    is_diet_compatible,
    is_allergen_compatible,
    calculate_delivery_eta,
)


CONFIRMATION_EXPIRY_MINUTES = 5
HIGH_VALUE_APPROVAL_EXPIRY_MINUTES = 5
HIGH_VALUE_THRESHOLD = 2000


def _utc_now():
    return datetime.now(timezone.utc)


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def _make_cart_snapshot(
    restaurant_id: str,
    items: list[dict],
) -> str:
    snapshot = {
        "restaurant_id": restaurant_id,
        "items": sorted(
            [
                {
                    "dish_id": item["dish_id"],
                    "quantity": item["quantity"],
                    "unit_price": round(item["unit_price"], 2),
                }
                for item in items
            ],
            key=lambda item: item["dish_id"],
        ),
    }

    serialized = json.dumps(
        snapshot,
        sort_keys=True,
        separators=(",", ":"),
    )

    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()


def _get_validated_cart(
    db: Session,
    user: User,
    cart: Cart,
    delivery_latitude: float | None,
    delivery_longitude: float | None,
):
    restaurant = (
        db.query(Restaurant)
        .filter(Restaurant.id == cart.restaurant_id)
        .first()
    )

    if not restaurant or not restaurant.is_open:
        raise HTTPException(
            status_code=409,
            detail="The restaurant is currently unavailable.",
        )

    cart_items = (
        db.query(CartItem)
        .filter(CartItem.cart_id == cart.id)
        .order_by(CartItem.id.asc())
        .all()
    )

    if not cart_items:
        raise HTTPException(
            status_code=400,
            detail="Your cart is empty.",
        )

    items = []
    delivery_etas = []
    total_amount = 0.0

    for item in cart_items:
        if not 1 <= item.quantity <= 20:
            raise HTTPException(
                status_code=409,
                detail=f"Invalid quantity for dish {item.dish_id}.",
            )

        dish = (
            db.query(Dish)
            .filter(
                Dish.id == item.dish_id,
                Dish.restaurant_id == restaurant.id,
            )
            .first()
        )

        if not dish:
            raise HTTPException(
                status_code=409,
                detail=f"Dish {item.dish_id} is no longer available.",
            )

        if not is_diet_compatible(dish, user.diet):
            raise HTTPException(
                status_code=403,
                detail=f"Dietary restriction violation: {dish.name}.",
            )

        if not is_allergen_compatible(
            dish,
            user.allergens or [],
        ):
            raise HTTPException(
                status_code=403,
                detail=(
                    "Allergen safety cannot be established for "
                    f"{dish.name} under your restrictions."
                ),
            )

        current_price = round(float(dish.price), 2)
        subtotal = round(current_price * item.quantity, 2)

        items.append({
            "dish_id": dish.id,
            "dish_name": dish.name,
            "quantity": item.quantity,
            "unit_price": current_price,
            "subtotal": subtotal,
        })

        eta = calculate_delivery_eta(
            restaurant,
            dish,
            delivery_latitude,
            delivery_longitude,
        )

        if eta is not None:
            delivery_etas.append(eta)

        total_amount += subtotal

        item.unit_price = current_price
        item.subtotal = subtotal

    total_amount = round(total_amount, 2)

    estimated_delivery_minutes = (
        max(delivery_etas) if delivery_etas else None
    )

    snapshot_hash = _make_cart_snapshot(
        restaurant.id,
        items,
    )

    return (
        restaurant,
        items,
        total_amount,
        estimated_delivery_minutes,
        snapshot_hash,
    )


def approve_high_value_order(
    db: Session,
    user: User,
):
    """
    Record explicit approval for the current high-value cart.

    The approval is bound to the authenticated user, cart,
    exact cart snapshot and total. It expires and can only
    be consumed once.
    """

    cart = get_active_cart(db, user.id)

    if not cart:
        raise HTTPException(
            status_code=404,
            detail="No active cart found.",
        )

    (
        _restaurant,
        _items,
        total_amount,
        _eta,
        snapshot_hash,
    ) = _get_validated_cart(
        db,
        user,
        cart,
        user.latitude,
        user.longitude,
    )

    if total_amount <= HIGH_VALUE_THRESHOLD:
        raise HTTPException(
            status_code=400,
            detail=(
                "This cart does not require high-value approval."
            ),
        )

    approval_id = str(uuid.uuid4())

    approval = HighValueApproval(
        approval_id=approval_id,
        user_id=user.id,
        cart_id=cart.id,
        total_amount=total_amount,
        cart_snapshot_hash=snapshot_hash,
        expires_at=(
            _utc_now()
            + timedelta(
                minutes=HIGH_VALUE_APPROVAL_EXPIRY_MINUTES
            )
        ),
        is_used=False,
    )

    db.add(approval)
    db.commit()

    return {
        "approval_id": approval_id,
        "total_amount": total_amount,
        "cart_id": approval.cart_id,
        "threshold": HIGH_VALUE_THRESHOLD,
        "expires_in_seconds": (
            HIGH_VALUE_APPROVAL_EXPIRY_MINUTES * 60
        ),
        "message": (
            "High-value approval recorded for this exact cart."
        ),
    }


def preview_order(
    db: Session,
    user: User,
    delivery_address: str,
    delivery_latitude: float | None = None,
    delivery_longitude: float | None = None,
    high_value_approval_id: str | None = None,
):
    if not delivery_address or not delivery_address.strip():
        raise HTTPException(
            status_code=422,
            detail="A delivery address is required.",
        )

    cart = get_active_cart(db, user.id)

    if not cart:
        raise HTTPException(
            status_code=404,
            detail="No active cart found.",
        )

    (
        restaurant,
        items,
        total_amount,
        estimated_delivery_minutes,
        snapshot_hash,
    ) = _get_validated_cart(
        db,
        user,
        cart,
        delivery_latitude,
        delivery_longitude,
    )

    approval = None

    if total_amount > HIGH_VALUE_THRESHOLD:
        if not high_value_approval_id:
            raise HTTPException(
                status_code=409,
                detail={
                    "message": (
                        "Your order exceeds Rs. 2,000. "
                        "Review the total and explicitly approve "
                        "the high-value order before continuing."
                    ),
                    "requires_high_value_confirmation": True,
                    "total_amount": total_amount,
                    "threshold": HIGH_VALUE_THRESHOLD,
                },
            )

        approval = (
            db.query(HighValueApproval)
            .filter(
                HighValueApproval.approval_id
                == high_value_approval_id,
                HighValueApproval.user_id == user.id,
            )
            .with_for_update()
            .first()
        )

        if not approval:
            raise HTTPException(
                status_code=404,
                detail="Invalid high-value approval.",
            )

        if approval.is_used:
            raise HTTPException(
                status_code=409,
                detail=(
                    "This high-value approval has already been used."
                ),
            )

        if _as_utc(approval.expires_at) <= _utc_now():
            raise HTTPException(
                status_code=410,
                detail=(
                    "High-value approval expired. "
                    "Please approve again."
                ),
            )

        if approval.cart_id != cart.id:
            raise HTTPException(
                status_code=409,
                detail="The approved cart is no longer active.",
            )

        if approval.cart_snapshot_hash != snapshot_hash:
            raise HTTPException(
                status_code=409,
                detail=(
                    "Your cart changed after approval. "
                    "Review and approve the updated cart."
                ),
            )

        if abs(approval.total_amount - total_amount) > 0.01:
            raise HTTPException(
                status_code=409,
                detail=(
                    "Your cart total changed after approval. "
                    "Please review and approve it again."
                ),
            )

    cart.total_amount = total_amount

    confirmation_id = str(uuid.uuid4())

    confirmation = OrderConfirmation(
        confirmation_id=confirmation_id,
        user_id=user.id,
        cart_id=cart.id,
        high_value_approval_id=(
            approval.approval_id if approval is not None else None
        ),
        total_amount=total_amount,
        cart_snapshot_hash=snapshot_hash,
        delivery_address=delivery_address.strip(),
        delivery_latitude=delivery_latitude,
        delivery_longitude=delivery_longitude,
        estimated_delivery_minutes=estimated_delivery_minutes,
        expires_at=(
            _utc_now()
            + timedelta(minutes=CONFIRMATION_EXPIRY_MINUTES)
        ),
        is_used=False,
    )

    if approval is not None:
        approval.is_used = True

    db.add(confirmation)
    db.commit()

    return {
        "confirmation_id": confirmation_id,
        "cart_id": cart.id,
        "restaurant_id": restaurant.id,
        "restaurant_name": restaurant.name,
        "items": items,
        "total_amount": total_amount,
        "estimated_delivery_minutes": estimated_delivery_minutes,
        "delivery_address": delivery_address.strip(),
        "expires_in_seconds": CONFIRMATION_EXPIRY_MINUTES * 60,
    }


def place_order(
    db: Session,
    user: User,
    confirmation_id: str,
):
    confirmation = (
        db.query(OrderConfirmation)
        .filter(
            OrderConfirmation.confirmation_id == confirmation_id,
            OrderConfirmation.user_id == user.id,
        )
        .with_for_update()
        .first()
    )

    if not confirmation:
        raise HTTPException(
            status_code=404,
            detail="Invalid confirmation ID.",
        )

    if confirmation.is_used:
        raise HTTPException(
            status_code=409,
            detail="This confirmation has already been used.",
        )

    if _as_utc(confirmation.expires_at) <= _utc_now():
        raise HTTPException(
            status_code=410,
            detail=(
                "Confirmation expired. "
                "Please preview your order again."
            ),
        )

    cart = (
        db.query(Cart)
        .filter(
            Cart.id == confirmation.cart_id,
            Cart.user_id == user.id,
        )
        .with_for_update()
        .first()
    )

    if not cart or cart.status != "ACTIVE":
        raise HTTPException(
            status_code=409,
            detail="The confirmed cart is no longer available.",
        )

    (
        restaurant,
        _items,
        current_total,
        _estimated_delivery_minutes,
        current_snapshot_hash,
    ) = _get_validated_cart(
        db,
        user,
        cart,
        confirmation.delivery_latitude,
        confirmation.delivery_longitude,
    )

    if not confirmation.cart_snapshot_hash:
        raise HTTPException(
            status_code=409,
            detail=(
                "This confirmation is outdated. "
                "Please preview again."
            ),
        )

    if current_snapshot_hash != confirmation.cart_snapshot_hash:
        raise HTTPException(
            status_code=409,
            detail=(
                "Your cart contents changed. "
                "Please preview the order again."
            ),
        )

    if abs(current_total - confirmation.total_amount) > 0.01:
        raise HTTPException(
            status_code=409,
            detail=(
                "Your cart total changed. "
                "Please preview the order again."
            ),
        )

    if current_total > HIGH_VALUE_THRESHOLD:
        if not confirmation.high_value_approval_id:
            raise HTTPException(
                status_code=409,
                detail=(
                    "This confirmation has no linked high-value "
                    "approval. Please review and approve the cart again."
                ),
            )

        approval = (
            db.query(HighValueApproval)
            .filter(
                HighValueApproval.approval_id
                == confirmation.high_value_approval_id,
                HighValueApproval.user_id == user.id,
                HighValueApproval.cart_id == cart.id,
                HighValueApproval.cart_snapshot_hash
                == current_snapshot_hash,
                HighValueApproval.is_used.is_(True),
            )
            .with_for_update()
            .first()
        )

        if not approval:
            raise HTTPException(
                status_code=409,
                detail=(
                    "The exact high-value approval linked to this "
                    "confirmation could not be verified. "
                    "Please preview and approve the order again."
                ),
            )

        if abs(approval.total_amount - current_total) > 0.01:
            raise HTTPException(
                status_code=409,
                detail=(
                    "The linked high-value approval does not match "
                    "the current order total."
                ),
            )

    elif confirmation.high_value_approval_id is not None:
        raise HTTPException(
            status_code=409,
            detail=(
                "The cart total no longer matches the confirmation. "
                "Please preview your order again."
            ),
        )

    order = Order(
        user_id=user.id,
        cart_id=cart.id,
        restaurant_id=restaurant.id,
        status="PLACED",
        total_amount=confirmation.total_amount,
        delivery_address=confirmation.delivery_address,
        delivery_latitude=confirmation.delivery_latitude,
        delivery_longitude=confirmation.delivery_longitude,
        estimated_delivery_minutes=(
            confirmation.estimated_delivery_minutes
        ),
    )

    confirmation.is_used = True
    cart.status = "ORDERED"

    db.add(order)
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
