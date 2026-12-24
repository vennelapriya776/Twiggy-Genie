from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.api.auth import get_current_user
from app.models.user import User
from app.schemas.cart import (
    AddToCartRequest,
    UpdateCartItemRequest,
    CartResponse,
)
from app.services.cart_service import (
    add_to_cart,
    view_cart,
    update_cart_item,
    remove_cart_item,
    clear_cart,
)

router = APIRouter(prefix="/api/cart", tags=["Shopping Cart"])


@router.post("/items", response_model=CartResponse, status_code=201)
def add_cart_item(
    data: AddToCartRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return add_to_cart(
        db=db,
        user=current_user,
        restaurant_id=data.restaurant_id,
        dish_id=data.dish_id,
        quantity=data.quantity,
    )


@router.get("", response_model=CartResponse)
def get_cart(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cart = view_cart(db=db, user_id=current_user.id)

    if cart is None:
        raise HTTPException(
            status_code=404,
            detail="Your cart is empty.",
        )

    return cart


@router.delete("")
def delete_cart(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return clear_cart(db=db, user_id=current_user.id)


@router.patch("/items/{dish_id}", response_model=CartResponse)
def update_item(
    dish_id: str,
    data: UpdateCartItemRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return update_cart_item(
        db=db,
        user_id=current_user.id,
        dish_id=dish_id,
        quantity=data.quantity,
    )


@router.delete("/items/{dish_id}")
def delete_item(
    dish_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return remove_cart_item(
        db=db,
        user_id=current_user.id,
        dish_id=dish_id,
    )
