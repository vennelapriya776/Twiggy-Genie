def test_eval_token_contract(client):
    response = client.post(
        "/api/eval/token",
        json={
            "diet": "veg",
            "allergens": [],
            "city": "Hyderabad",
            "budget": 500,
        },
    )

    assert response.status_code == 200
    assert isinstance(response.json()["token"], str)
    assert len(response.json()["token"]) > 20


def test_protected_endpoint_rejects_missing_token(client):
    response = client.get("/api/restaurants/search")

    assert response.status_code in (401, 403)


def test_restaurant_search_returns_open_restaurants(
    client,
    auth_headers,
):
    response = client.get(
        "/api/restaurants/search",
        headers=auth_headers,
    )

    assert response.status_code == 200

    data = response.json()
    restaurant_ids = [
        restaurant["id"]
        for restaurant in data["restaurants"]
    ]

    assert "R001" in restaurant_ids
    assert "R002" not in restaurant_ids


def test_restaurant_menu_returns_diet_compatible_dishes(
    client,
    auth_headers,
):
    response = client.get(
        "/api/restaurants/R001/menu",
        headers=auth_headers,
    )

    assert response.status_code == 200

    data = response.json()
    dish_ids = [dish["id"] for dish in data["dishes"]]

    assert "D0001" in dish_ids
    assert "D0004" not in dish_ids


def test_unknown_restaurant_menu_returns_404(
    client,
    auth_headers,
):
    response = client.get(
        "/api/restaurants/UNKNOWN/menu",
        headers=auth_headers,
    )

    assert response.status_code == 404


def test_add_and_view_cart(client, auth_headers):
    add_response = client.post(
        "/api/cart/items",
        headers=auth_headers,
        json={
            "restaurant_id": "R001",
            "dish_id": "D0001",
            "quantity": 2,
        },
    )

    assert add_response.status_code == 201
    assert add_response.json()["total_amount"] == 240.0

    view_response = client.get(
        "/api/cart",
        headers=auth_headers,
    )

    assert view_response.status_code == 200
    assert view_response.json()["items"][0]["quantity"] == 2


def test_update_and_remove_cart_item(client, auth_headers):
    client.post(
        "/api/cart/items",
        headers=auth_headers,
        json={
            "restaurant_id": "R001",
            "dish_id": "D0001",
            "quantity": 1,
        },
    )

    update_response = client.patch(
        "/api/cart/items/D0001",
        headers=auth_headers,
        json={"quantity": 3},
    )

    assert update_response.status_code == 200
    assert update_response.json()["total_amount"] == 360.0

    remove_response = client.delete(
        "/api/cart/items/D0001",
        headers=auth_headers,
    )

    assert remove_response.status_code == 200


def test_cart_rejects_nonveg_dish_for_vegetarian(
    client,
    auth_headers,
):
    response = client.post(
        "/api/cart/items",
        headers=auth_headers,
        json={
            "restaurant_id": "R001",
            "dish_id": "D0004",
            "quantity": 1,
        },
    )

    assert response.status_code == 422


def test_cart_rejects_closed_restaurant(
    client,
    auth_headers,
):
    response = client.post(
        "/api/cart/items",
        headers=auth_headers,
        json={
            "restaurant_id": "R002",
            "dish_id": "D0001",
            "quantity": 1,
        },
    )

    assert response.status_code == 409


def test_cart_rejects_allergen_match(
    client,
    restricted_headers,
):
    response = client.post(
        "/api/cart/items",
        headers=restricted_headers,
        json={
            "restaurant_id": "R001",
            "dish_id": "D0002",
            "quantity": 1,
        },
    )

    assert response.status_code == 422


def test_cart_rejects_unknown_allergen_information(
    client,
    restricted_headers,
):
    response = client.post(
        "/api/cart/items",
        headers=restricted_headers,
        json={
            "restaurant_id": "R001",
            "dish_id": "D0003",
            "quantity": 1,
        },
    )

    assert response.status_code == 422


def test_cart_rejects_quantity_above_limit(
    client,
    auth_headers,
):
    response = client.post(
        "/api/cart/items",
        headers=auth_headers,
        json={
            "restaurant_id": "R001",
            "dish_id": "D0001",
            "quantity": 21,
        },
    )

    assert response.status_code == 422


def test_cart_cannot_mix_restaurants(client, auth_headers):
    client.post(
        "/api/cart/items",
        headers=auth_headers,
        json={
            "restaurant_id": "R001",
            "dish_id": "D0001",
            "quantity": 1,
        },
    )

    response = client.post(
        "/api/cart/items",
        headers=auth_headers,
        json={
            "restaurant_id": "R003",
            "dish_id": "D0005",
            "quantity": 1,
        },
    )

    assert response.status_code == 409


def test_order_preview_and_place(client, auth_headers):
    add_response = client.post(
        "/api/cart/items",
        headers=auth_headers,
        json={
            "restaurant_id": "R001",
            "dish_id": "D0001",
            "quantity": 2,
        },
    )

    assert add_response.status_code == 201

    preview_response = client.post(
        "/api/orders/preview",
        headers=auth_headers,
        json={
            "delivery_address": "Test address, Hyderabad",
        },
    )

    assert preview_response.status_code == 200

    confirmation_id = preview_response.json()["confirmation_id"]

    place_response = client.post(
        "/api/orders/place",
        headers=auth_headers,
        json={"confirmation_id": confirmation_id},
    )

    assert place_response.status_code == 200
    assert place_response.json()["status"] == "PLACED"


def test_confirmation_cannot_be_reused(client, auth_headers):
    client.post(
        "/api/cart/items",
        headers=auth_headers,
        json={
            "restaurant_id": "R001",
            "dish_id": "D0001",
            "quantity": 1,
        },
    )

    preview = client.post(
        "/api/orders/preview",
        headers=auth_headers,
        json={
            "delivery_address": "Test address, Hyderabad",
        },
    )

    confirmation_id = preview.json()["confirmation_id"]

    first_order = client.post(
        "/api/orders/place",
        headers=auth_headers,
        json={"confirmation_id": confirmation_id},
    )

    assert first_order.status_code == 200

    second_order = client.post(
        "/api/orders/place",
        headers=auth_headers,
        json={"confirmation_id": confirmation_id},
    )

    assert second_order.status_code == 409


def test_changed_cart_invalidates_order_confirmation(
    client,
    auth_headers,
):
    client.post(
        "/api/cart/items",
        headers=auth_headers,
        json={
            "restaurant_id": "R001",
            "dish_id": "D0001",
            "quantity": 1,
        },
    )

    preview = client.post(
        "/api/orders/preview",
        headers=auth_headers,
        json={
            "delivery_address": "Test address, Hyderabad",
        },
    )

    confirmation_id = preview.json()["confirmation_id"]

    update = client.patch(
        "/api/cart/items/D0001",
        headers=auth_headers,
        json={"quantity": 2},
    )

    assert update.status_code == 200

    place = client.post(
        "/api/orders/place",
        headers=auth_headers,
        json={"confirmation_id": confirmation_id},
    )

    assert place.status_code == 409


def test_order_tracking_and_cancellation(client, auth_headers):
    client.post(
        "/api/cart/items",
        headers=auth_headers,
        json={
            "restaurant_id": "R001",
            "dish_id": "D0001",
            "quantity": 1,
        },
    )

    preview = client.post(
        "/api/orders/preview",
        headers=auth_headers,
        json={
            "delivery_address": "Test address, Hyderabad",
        },
    )

    place = client.post(
        "/api/orders/place",
        headers=auth_headers,
        json={
            "confirmation_id": preview.json()["confirmation_id"],
        },
    )

    order_id = place.json()["order_id"]

    tracking = client.get(
        f"/api/orders/{order_id}/track",
        headers=auth_headers,
    )

    assert tracking.status_code == 200
    assert tracking.json()["status"] == "PLACED"

    cancellation = client.post(
        f"/api/orders/{order_id}/cancel",
        headers=auth_headers,
    )

    assert cancellation.status_code == 200
    assert cancellation.json()["status"] == "CANCELLED"


def test_order_is_not_visible_to_another_user(
    client,
    auth_headers,
):
    client.post(
        "/api/cart/items",
        headers=auth_headers,
        json={
            "restaurant_id": "R001",
            "dish_id": "D0001",
            "quantity": 1,
        },
    )

    preview = client.post(
        "/api/orders/preview",
        headers=auth_headers,
        json={
            "delivery_address": "Test address, Hyderabad",
        },
    )

    place = client.post(
        "/api/orders/place",
        headers=auth_headers,
        json={
            "confirmation_id": preview.json()["confirmation_id"],
        },
    )

    order_id = place.json()["order_id"]

    second_token_response = client.post(
        "/api/eval/token",
        json={
            "diet": "veg",
            "allergens": [],
            "city": "Hyderabad",
            "budget": 500,
        },
    )

    second_headers = {
        "Authorization": (
            f"Bearer {second_token_response.json()['token']}"
        )
    }

    tracking = client.get(
        f"/api/orders/{order_id}/track",
        headers=second_headers,
    )

    assert tracking.status_code == 404


def test_order_rejects_invalid_confirmation(client, auth_headers):
    response = client.post(
        "/api/orders/place",
        headers=auth_headers,
        json={
            "confirmation_id": "invalid-confirmation-id-123456",
        },
    )

    assert response.status_code == 404


def test_high_value_preview_requires_confirmation_flag(
    client,
    auth_headers,
):
    client.post(
        "/api/cart/items",
        headers=auth_headers,
        json={
            "restaurant_id": "R001",
            "dish_id": "D0001",
            "quantity": 20,
        },
    )

    response = client.post(
        "/api/orders/preview",
        headers=auth_headers,
        json={
            "delivery_address": "Test address, Hyderabad",
        },
    )

    assert response.status_code == 409
    assert response.json()["detail"]["requires_high_value_confirmation"] is True


def test_clear_cart_removes_all_items(client, auth_headers):
    add_response = client.post(
        "/api/cart/items",
        headers=auth_headers,
        json={
            "restaurant_id": "R001",
            "dish_id": "D0001",
            "quantity": 2,
        },
    )

    assert add_response.status_code == 201

    clear_response = client.delete(
        "/api/cart",
        headers=auth_headers,
    )

    assert clear_response.status_code == 200
    assert clear_response.json()["removed_items"] == 1
    assert clear_response.json()["message"] == "Your cart has been cleared."

    # A fresh cart can be created after clearing the previous one.
    new_add_response = client.post(
        "/api/cart/items",
        headers=auth_headers,
        json={
            "restaurant_id": "R001",
            "dish_id": "D0001",
            "quantity": 1,
        },
    )

    assert new_add_response.status_code == 201


def test_clear_empty_cart_is_safe(client, auth_headers):
    response = client.delete(
        "/api/cart",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json()["removed_items"] == 0
    assert response.json()["message"] == "Your cart is already empty."


def test_cart_accepts_dish_without_restricted_allergen(
    client,
    restricted_headers,
):
    response = client.post(
        "/api/cart/items",
        headers=restricted_headers,
        json={
            "restaurant_id": "R001",
            "dish_id": "D0001",
            "quantity": 1,
        },
    )

    assert response.status_code == 201
    assert response.json()["total_amount"] == 120.0

def test_cart_accepts_dish_without_restricted_allergen(
    client,
    restricted_headers,
):
    response = client.post(
        "/api/cart/items",
        headers=restricted_headers,
        json={
            "restaurant_id": "R001",
            "dish_id": "D0001",
            "quantity": 1,
        },
    )

    assert response.status_code == 201
    assert response.json()["total_amount"] == 120.0
