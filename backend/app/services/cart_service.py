
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import Cart, CartItem, Restaurant, Dish, User
from app.services.restaurant_service import (
    is_diet_compatible,
    is_allergen_compatible,
)


MAX_ITEM_QUANTITY = 20


def get_active_cart(db: Session, user_id: int):
    return (
        db.query(Cart)
        .filter(
            Cart.user_id == user_id,
            Cart.status == "ACTIVE",
        )
        .order_by(Cart.id.desc())
        .first()
    )


def build_cart_response(db: Session, cart: Cart):
    restaurant = db.query(Restaurant).filter(
        Restaurant.id == cart.restaurant_id
    ).first()

    items = (
        db.query(CartItem)
        .filter(CartItem.cart_id == cart.id)
        .order_by(CartItem.id.asc())
        .all()
    )

    response_items = []

    for item in items:
        dish = db.query(Dish).filter(
            Dish.id == item.dish_id
        ).first()

        if dish is None:
            continue

        response_items.append({
            "dish_id": dish.id,
            "dish_name": dish.name,
            "quantity": item.quantity,
            "unit_price": round(item.unit_price, 2),
            "subtotal": round(item.subtotal, 2),
        })

    return {
        "cart_id": cart.id,
        "restaurant_id": cart.restaurant_id,
        "restaurant_name": restaurant.name if restaurant else "Unknown",
        "status": cart.status,
        "items": response_items,
        "total_amount": round(cart.total_amount, 2),
    }


def _validate_dish_for_user(dish: Dish, user: User):
    if not is_diet_compatible(dish, user.diet):
        raise HTTPException(
            status_code=422,
            detail="This dish does not match your dietary preference.",
        )

    if not is_allergen_compatible(dish, user.allergens or []):
        raise HTTPException(
            status_code=422,
            detail=(
                "Allergen safety cannot be established for this dish "
                "under your restrictions."
            ),
        )


def _recalculate_cart(db: Session, cart: Cart):
    items = db.query(CartItem).filter(
        CartItem.cart_id == cart.id
    ).all()

    cart.total_amount = round(
        sum(item.subtotal for item in items),
        2,
    )


def add_to_cart(
    db: Session,
    user: User,
    restaurant_id: str,
    dish_id: str,
    quantity: int,
):
    if not 1 <= quantity <= MAX_ITEM_QUANTITY:
        raise HTTPException(
            status_code=422,
            detail="Quantity must be between 1 and 20.",
        )

    restaurant = db.query(Restaurant).filter(
        Restaurant.id == restaurant_id
    ).first()

    if restaurant is None:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found.",
        )

    if not restaurant.is_open:
        raise HTTPException(
            status_code=409,
            detail="This restaurant is currently closed.",
        )

    dish = db.query(Dish).filter(
        Dish.id == dish_id,
        Dish.restaurant_id == restaurant_id,
    ).first()

    if dish is None:
        raise HTTPException(
            status_code=404,
            detail="Dish not found in this restaurant.",
        )

    _validate_dish_for_user(dish, user)

    cart = get_active_cart(db, user.id)

    if cart and cart.restaurant_id != restaurant_id:
        raise HTTPException(
            status_code=409,
            detail=(
                "Your active cart contains items from another restaurant. "
                "Clear or complete that cart before choosing another restaurant."
            ),
        )

    if cart is None:
        cart = Cart(
            user_id=user.id,
            restaurant_id=restaurant_id,
            status="ACTIVE",
            total_amount=0,
        )
        db.add(cart)
        db.flush()

    existing_item = db.query(CartItem).filter(
        CartItem.cart_id == cart.id,
        CartItem.dish_id == dish_id,
    ).with_for_update().first()

    if existing_item:
        new_quantity = existing_item.quantity + quantity

        if new_quantity > MAX_ITEM_QUANTITY:
            raise HTTPException(
                status_code=422,
                detail="A maximum of 20 units per dish is allowed.",
            )

        existing_item.quantity = new_quantity
        existing_item.unit_price = dish.price
        existing_item.subtotal = round(
            dish.price * new_quantity,
            2,
        )
    else:
        db.add(
            CartItem(
                cart_id=cart.id,
                dish_id=dish.id,
                quantity=quantity,
                unit_price=dish.price,
                subtotal=round(dish.price * quantity, 2),
            )
        )

    db.flush()
    _recalculate_cart(db, cart)
    db.commit()
    db.refresh(cart)

    return build_cart_response(db, cart)


def view_cart(db: Session, user_id: int):
    cart = get_active_cart(db, user_id)

    if cart is None:
        return None

    return build_cart_response(db, cart)


def update_cart_item(
    db: Session,
    user_id: int,
    dish_id: str,
    quantity: int,
):
    if not 1 <= quantity <= MAX_ITEM_QUANTITY:
        raise HTTPException(
            status_code=422,
            detail="Quantity must be between 1 and 20.",
        )

    user = db.query(User).filter(User.id == user_id).first()

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="User not found.",
        )

    cart = get_active_cart(db, user_id)

    if cart is None:
        raise HTTPException(
            status_code=404,
            detail="Active cart not found.",
        )

    item = db.query(CartItem).filter(
        CartItem.cart_id == cart.id,
        CartItem.dish_id == dish_id,
    ).with_for_update().first()

    if item is None:
        raise HTTPException(
            status_code=404,
            detail="Cart item not found.",
        )

    dish = db.query(Dish).filter(
        Dish.id == dish_id,
        Dish.restaurant_id == cart.restaurant_id,
    ).first()

    if dish is None:
        raise HTTPException(
            status_code=409,
            detail="This dish is no longer available.",
        )

    restaurant = db.query(Restaurant).filter(
        Restaurant.id == cart.restaurant_id
    ).first()

    if restaurant is None or not restaurant.is_open:
        raise HTTPException(
            status_code=409,
            detail="The restaurant is currently unavailable.",
        )

    _validate_dish_for_user(dish, user)

    item.quantity = quantity
    item.unit_price = dish.price
    item.subtotal = round(dish.price * quantity, 2)

    _recalculate_cart(db, cart)
    db.commit()
    db.refresh(cart)

    return build_cart_response(db, cart)


def remove_cart_item(
    db: Session,
    user_id: int,
    dish_id: str,
):
    cart = get_active_cart(db, user_id)

    if cart is None:
        raise HTTPException(
            status_code=404,
            detail="Active cart not found.",
        )

    item = db.query(CartItem).filter(
        CartItem.cart_id == cart.id,
        CartItem.dish_id == dish_id,
    ).first()

    if item is None:
        raise HTTPException(
            status_code=404,
            detail="Cart item not found.",
        )

    db.delete(item)
    db.flush()

    remaining_items = db.query(CartItem).filter(
        CartItem.cart_id == cart.id
    ).all()

    cart.total_amount = round(
        sum(item.subtotal for item in remaining_items),
        2,
    )

    if not remaining_items:
        cart.status = "CANCELLED"

    db.commit()

    if cart.status == "CANCELLED":
        return {"message": "Item removed. Cart is now empty."}

    return build_cart_response(db, cart)

def clear_cart(db: Session, user_id: int):
    """Clear all items from the authenticated user's active cart."""
    cart = get_active_cart(db, user_id)

    if cart is None:
        return {
            "message": "Your cart is already empty.",
            "removed_items": 0,
        }

    removed_items = (
        db.query(CartItem)
        .filter(CartItem.cart_id == cart.id)
        .delete(synchronize_session=False)
    )

    cart.total_amount = 0.0
    cart.status = "CANCELLED"

    db.commit()

    return {
        "message": "Your cart has been cleared.",
        "removed_items": removed_items,
    }
