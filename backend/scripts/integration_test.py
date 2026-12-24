
import asyncio
import json
import sys
import traceback

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


API_URL = "http://127.0.0.1:8000"
MCP_URL = "http://127.0.0.1:8001/mcp"

PROFILE = {
    "diet": "veg",
    "allergens": [],
    "city": "Hyderabad",
    "budget": 500,
}

EXPECTED_MCP_TOOLS = {
    "search_restaurants",
    "get_menu",
    "add_to_cart",
    "view_cart",
    "preview_order",
    "place_order",
    "track_order",
    "cancel_order",
}


def check(condition, message):
    if not condition:
        raise AssertionError(message)
    print(f"[PASS] {message}")


def create_token(client):
    response = client.post("/api/eval/token", json=PROFILE)
    response.raise_for_status()

    token = response.json().get("token")
    check(bool(token), "Evaluation token created")
    return token


def choose_restaurant_and_dish(client, headers):
    response = client.get(
        "/api/restaurants/search",
        params={"max_budget": PROFILE["budget"]},
        headers=headers,
    )
    response.raise_for_status()

    for restaurant in response.json()["restaurants"]:
        restaurant_id = restaurant["id"]

        menu_response = client.get(
            f"/api/restaurants/{restaurant_id}/menu",
            headers=headers,
        )

        if menu_response.status_code != 200:
            continue

        dishes = [
            dish
            for dish in menu_response.json()["dishes"]
            if dish["price"] <= PROFILE["budget"]
        ]

        if dishes:
            check(True, "Restaurant and eligible menu found")
            return restaurant_id, dishes[0]

    raise AssertionError("No eligible restaurant and dish found.")


def run_rest_api_tests():
    print("\n========== REST API TESTS ==========")

    with httpx.Client(base_url=API_URL, timeout=30) as client:
        token = create_token(client)
        headers = {"Authorization": f"Bearer {token}"}

        restaurant_id, dish = choose_restaurant_and_dish(
            client, headers
        )
        dish_id = dish["id"]

        response = client.post(
            "/api/cart/items",
            headers=headers,
            json={
                "restaurant_id": restaurant_id,
                "dish_id": dish_id,
                "quantity": 1,
            },
        )
        response.raise_for_status()
        check(True, "Add item to cart")

        response = client.get("/api/cart", headers=headers)
        response.raise_for_status()
        check(bool(response.json()["items"]), "View cart")

        response = client.patch(
            f"/api/cart/items/{dish_id}",
            headers=headers,
            json={"quantity": 2},
        )
        response.raise_for_status()
        check(True, "Update cart item")

        response = client.delete(
            f"/api/cart/items/{dish_id}",
            headers=headers,
        )
        response.raise_for_status()
        check(True, "Remove cart item")

        response = client.post(
            "/api/cart/items",
            headers=headers,
            json={
                "restaurant_id": restaurant_id,
                "dish_id": dish_id,
                "quantity": 1,
            },
        )
        response.raise_for_status()
        check(True, "Re-add item for checkout")

        response = client.post(
            "/api/orders/preview",
            headers=headers,
            json={
                "delivery_address": "Integration Test Address, Hyderabad",
                "high_value_confirmed": False,
            },
        )
        response.raise_for_status()

        confirmation_id = response.json()["confirmation_id"]
        check(bool(confirmation_id), "Order preview")

        response = client.post(
            "/api/orders/place",
            headers=headers,
            json={"confirmation_id": confirmation_id},
        )
        response.raise_for_status()

        order_id = response.json()["order_id"]
        check(bool(order_id), "Place order")

        response = client.get(
            f"/api/orders/{order_id}/track",
            headers=headers,
        )
        response.raise_for_status()
        check(True, "Track order")

        response = client.post(
            f"/api/orders/{order_id}/cancel",
            headers=headers,
        )

        if response.status_code == 200:
            check(True, "Cancel eligible order")
        elif response.status_code in (400, 409):
            print("[INFO] Order was no longer cancellable.")
        else:
            response.raise_for_status()

        response = client.post(
            "/api/orders/place",
            headers=headers,
            json={"confirmation_id": confirmation_id},
        )
        check(
            response.status_code >= 400,
            "Reject reused confirmation ID",
        )


def parse_tool_result(result):
    if result.isError:
        raise RuntimeError(f"MCP tool error: {result.content}")

    structured = getattr(result, "structuredContent", None)

    if structured is None:
        structured = getattr(result, "structured_content", None)

    if structured is not None:
        return structured

    parsed_items = []

    for item in result.content:
        if getattr(item, "type", None) == "text":
            try:
                parsed_items.append(json.loads(item.text))
            except (TypeError, ValueError):
                parsed_items.append(item.text)

    if not parsed_items:
        return None

    if len(parsed_items) == 1:
        return parsed_items[0]

    return parsed_items


async def call_tool(session, name, arguments=None):
    result = await session.call_tool(
        name,
        arguments=arguments or {},
    )
    return parse_tool_result(result)


async def run_mcp_tests():
    print("\n========== MCP SERVER TESTS ==========")

    with httpx.Client(base_url=API_URL, timeout=30) as client:
        token = create_token(client)

    headers = {"Authorization": f"Bearer {token}"}

    print("[INFO] Connecting to MCP server:", MCP_URL)

    async with streamablehttp_client(
        MCP_URL,
        headers=headers,
    ) as (read_stream, write_stream, _):

        async with ClientSession(
            read_stream,
            write_stream,
        ) as session:

            await session.initialize()
            check(True, "MCP initialization")

            tools_response = await session.list_tools()

            actual_tools = {
                tool.name for tool in tools_response.tools
            }

            missing = EXPECTED_MCP_TOOLS - actual_tools

            if missing:
                raise AssertionError(
                    f"Missing MCP tools: {sorted(missing)}"
                )

            check(
                True,
                "All eight required MCP tools are registered",
            )

            restaurants = await call_tool(
                session,
                "search_restaurants",
                {"max_budget": PROFILE["budget"]},
            )

            if isinstance(restaurants, dict):
                restaurants = restaurants.get(
                    "restaurants",
                    restaurants.get("results", []),
                )

            check(
                isinstance(restaurants, list) and bool(restaurants),
                "MCP restaurant search",
            )

            restaurant_id = restaurants[0]["id"]

            menu = await call_tool(
                session,
                "get_menu",
                {"restaurant_id": restaurant_id},
            )

            check(
                isinstance(menu, dict) and bool(menu.get("dishes")),
                "MCP menu retrieval",
            )

            dish = next(
                (
                    item for item in menu["dishes"]
                    if item["price"] <= PROFILE["budget"]
                ),
                None,
            )

            check(dish is not None, "Eligible MCP dish found")

            await call_tool(
                session,
                "add_to_cart",
                {
                    "restaurant_id": restaurant_id,
                    "dish_id": dish["id"],
                    "quantity": 1,
                },
            )
            check(True, "MCP add to cart")

            cart = await call_tool(session, "view_cart")
            check(
                isinstance(cart, dict) and bool(cart.get("items")),
                "MCP view cart",
            )

            preview = await call_tool(
                session,
                "preview_order",
                {
                    "delivery_address": (
                        "MCP Integration Test Address, Hyderabad"
                    ),
                    "high_value_confirmed": False,
                },
            )

            confirmation_id = preview["confirmation_id"]
            check(bool(confirmation_id), "MCP order preview")

            placed = await call_tool(
                session,
                "place_order",
                {"confirmation_id": confirmation_id},
            )

            order_id = placed["order_id"]
            check(bool(order_id), "MCP place order")

            tracking = await call_tool(
                session,
                "track_order",
                {"order_id": order_id},
            )
            check(tracking is not None, "MCP track order")

            try:
                await call_tool(
                    session,
                    "cancel_order",
                    {"order_id": order_id},
                )
                check(True, "MCP cancel order")
            except Exception as error:
                print(
                    "[INFO] Cancellation could not complete:",
                    error,
                )


def main():
    try:
        run_rest_api_tests()
        asyncio.run(run_mcp_tests())

    except BaseException:
        print("\n[FAIL] Integration test stopped.")
        traceback.print_exc()
        sys.exit(1)

    print("\n========== TEST RUN COMPLETED ==========")
    print("Review any [INFO] messages above.")


if __name__ == "__main__":
    main()
