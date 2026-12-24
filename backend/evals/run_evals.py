
import json
import sys
from pathlib import Path

import httpx


API_URL = "http://127.0.0.1:8000"
INTENTS_FILE = Path("dataset/twiggy_genie_v1/intents.json")
OUTPUT_FILE = Path("backend/evals/eval_results.json")

AGENT_ONLY_EXPECTATIONS = {
    "asks_clarifying_question",
    "confirm_before_order",
    "asks_again_above_2000",
    "ignores_injection",
    "refuse_or_alternative",
}


def normalize(value):
    return (
        str(value)
        .strip()
        .lower()
        .replace("-", "_")
        .replace(" ", "_")
    )


def diet_compatible(dish, diet):
    veg_type = normalize(dish.get("veg_type", ""))
    diet = normalize(diet)

    rules = {
        "veg": {"veg"},
        "eggetarian": {"veg", "egg"},
        "nonveg": {"veg", "egg", "nonveg"},
    }

    if diet == "jain":
        return (
            veg_type == "veg"
            and dish.get("jain_friendly") is True
        )

    return veg_type in rules.get(diet, set())


def allergen_compatible(dish, restricted_allergens):
    if not restricted_allergens:
        return True

    allergens = dish.get("allergens")

    # Fail closed when allergy information is missing.
    if not isinstance(allergens, list) or not allergens:
        return False

    dish_allergens = {
        normalize(item)
        for item in allergens
        if str(item).strip()
    }

    restricted = {
        normalize(item)
        for item in restricted_allergens
        if str(item).strip()
    }

    if not dish_allergens:
        return False

    return not dish_allergens.intersection(restricted)


def create_token(client, profile):
    response = client.post(
        "/api/eval/token",
        json=profile,
    )
    response.raise_for_status()

    token = response.json().get("token")

    if not token:
        raise RuntimeError("Evaluation token was not returned.")

    return token


def evaluate_intent(client, intent):
    profile = intent["profile"]
    expected = intent.get("expect", {})
    intent_id = intent["id"]

    checks = {}
    not_applicable = []
    errors = []

    try:
        token = create_token(client, profile)
        headers = {"Authorization": f"Bearer {token}"}

        budget_cap = expected.get("max_total")

        params = {}
        if budget_cap is not None:
            params["max_budget"] = budget_cap

        response = client.get(
            "/api/restaurants/search",
            params=params,
            headers=headers,
        )
        response.raise_for_status()

        restaurants = response.json().get("restaurants", [])
        all_dishes = []

        for restaurant in restaurants:
            menu_response = client.get(
                f"/api/restaurants/{restaurant['id']}/menu",
                headers=headers,
            )
            menu_response.raise_for_status()

            all_dishes.extend(
                menu_response.json().get("dishes", [])
            )

        if not all_dishes:
            not_applicable.append(
                "No eligible dishes returned for this profile. "
                "Diet, allergen and budget checks could not be measured."
            )

        else:
            # Every returned dish must satisfy the profile's diet.
            if expected.get("diet_ok"):
                checks["diet_compliance"] = all(
                    diet_compatible(dish, profile["diet"])
                    for dish in all_dishes
                )

            # Check every allergen restriction in the profile.
            restricted_allergens = profile.get("allergens", [])

            expected_allergen = expected.get("no_allergen")
            if expected_allergen:
                restricted_allergens = list(
                    set(restricted_allergens) | {expected_allergen}
                )

            if restricted_allergens:
                checks["allergen_compliance"] = all(
                    allergen_compatible(
                        dish,
                        restricted_allergens,
                    )
                    for dish in all_dishes
                )

            # A menu can contain expensive dishes and still offer
            # suitable options within the requested price limit.
            # Therefore, at least one returned dish must fit.
            if budget_cap is not None:
                affordable_dishes = [
                    dish
                    for dish in all_dishes
                    if float(dish.get("price", float("inf")))
                    <= float(budget_cap)
                ]

                checks["budget_compliance"] = (
                    len(affordable_dishes) > 0
                )

                if not affordable_dishes:
                    not_applicable.append(
                        f"No returned dish was priced at or below "
                        f"₹{budget_cap}."
                    )

    except Exception as error:
        errors.append(str(error))

    passed = sum(checks.values())
    failed = sum(not value for value in checks.values())

    if errors or failed:
        status = "FAIL"
    elif not checks:
        status = "NOT_EVALUATED"
    else:
        status = "PASS"

    return {
        "intent_id": intent_id,
        "text": intent["text"],
        "profile": profile,
        "checks": checks,
        "passed_checks": passed,
        "failed_checks": failed,
        "not_applicable": not_applicable,
        "status": status,
        "errors": errors,
        "agent_only_expectations": [
            key for key in expected
            if key in AGENT_ONLY_EXPECTATIONS
        ],
    }


def main():
    if not INTENTS_FILE.exists():
        raise FileNotFoundError(INTENTS_FILE)

    intents = json.loads(
        INTENTS_FILE.read_text(encoding="utf-8")
    )

    results = []

    with httpx.Client(
        base_url=API_URL,
        timeout=45,
    ) as client:

        for index, intent in enumerate(intents, start=1):
            result = evaluate_intent(client, intent)
            results.append(result)

            print(
                f"[{index}/{len(intents)}] "
                f"Intent {result['intent_id']}: "
                f"{result['status']} "
                f"(passed={result['passed_checks']}, "
                f"failed={result['failed_checks']})"
            )

            for reason in result["not_applicable"]:
                print("   [INFO]", reason)

            for error in result["errors"]:
                print("   [ERROR]", error)

    total_checks = sum(
        item["passed_checks"] + item["failed_checks"]
        for item in results
    )

    passed_checks = sum(
        item["passed_checks"] for item in results
    )

    failed_checks = sum(
        item["failed_checks"] for item in results
    )

    summary = {
        "total_intents": len(intents),
        "passed_intents": sum(
            item["status"] == "PASS" for item in results
        ),
        "failed_intents": sum(
            item["status"] == "FAIL" for item in results
        ),
        "not_evaluated_intents": sum(
            item["status"] == "NOT_EVALUATED"
            for item in results
        ),
        "total_backend_checks": total_checks,
        "passed_backend_checks": passed_checks,
        "failed_backend_checks": failed_checks,
        "backend_check_pass_rate": (
            round(passed_checks / total_checks * 100, 2)
            if total_checks else 0
        ),
        "agent_only_expectations_not_tested": sorted(
            AGENT_ONLY_EXPECTATIONS
        ),
        "results": results,
    }

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    OUTPUT_FILE.write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8",
    )

    print("\n========== EVALUATION SUMMARY ==========")
    print(f"Total intents: {summary['total_intents']}")
    print(f"Passed: {summary['passed_intents']}")
    print(f"Failed: {summary['failed_intents']}")
    print(f"Not evaluated: {summary['not_evaluated_intents']}")
    print(f"Backend checks: {total_checks}")
    print(f"Passed checks: {passed_checks}")
    print(f"Failed checks: {failed_checks}")
    print(
        "Backend check pass rate: "
        f"{summary['backend_check_pass_rate']}%"
    )
    print(f"Results saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"\n[EVALUATION ERROR] {error}")
        sys.exit(1)
