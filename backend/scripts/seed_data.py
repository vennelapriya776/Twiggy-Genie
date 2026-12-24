
import csv
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = PROJECT_ROOT / "backend"
DATASET_DIR = PROJECT_ROOT / "dataset" / "twiggy_genie_v1"

sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy.orm import Session
from app.db.session import engine
from app.models import Restaurant, Dish


def parse_bool(value):
    return str(value).strip().lower() in {"true", "1", "yes"}


def read_csv(filename):
    file_path = DATASET_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(
            f"Dataset file not found: {file_path}"
        )

    with file_path.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        return list(csv.DictReader(file))


def validate_dataset(restaurants, dishes):
    errors = []

    restaurant_ids = [row["id"] for row in restaurants]
    dish_ids = [row["id"] for row in dishes]

    if len(restaurant_ids) != len(set(restaurant_ids)):
        errors.append("Duplicate restaurant IDs found.")

    if len(dish_ids) != len(set(dish_ids)):
        errors.append("Duplicate dish IDs found.")

    restaurant_id_set = set(restaurant_ids)

    for row in restaurants:
        try:
            rating = float(row["rating"])
            price_band = int(row["price_band"])
            lat = float(row["lat"])
            lng = float(row["lng"])

            if not 0 <= rating <= 5:
                errors.append(
                    f"Restaurant {row['id']}: invalid rating."
                )

            if price_band < 1:
                errors.append(
                    f"Restaurant {row['id']}: invalid price band."
                )

            if not -90 <= lat <= 90 or not -180 <= lng <= 180:
                errors.append(
                    f"Restaurant {row['id']}: invalid coordinates."
                )

        except (ValueError, TypeError, KeyError):
            errors.append(
                f"Restaurant {row.get('id', 'UNKNOWN')}: invalid numeric field."
            )

    for row in dishes:
        dish_id = row.get("id", "UNKNOWN")

        try:
            spice_level = int(row["spice_level"])
            price = float(row["price"])
            prep_minutes = int(row["prep_minutes"])
            rating = float(row["rating"])

            if not 1 <= spice_level <= 5:
                errors.append(
                    f"Dish {dish_id}: spice_level must be 1–5."
                )

            if price <= 0:
                errors.append(
                    f"Dish {dish_id}: price must be positive."
                )

            if prep_minutes <= 0:
                errors.append(
                    f"Dish {dish_id}: prep_minutes must be positive."
                )

            if not 0 <= rating <= 5:
                errors.append(
                    f"Dish {dish_id}: rating must be 0–5."
                )

            if row["restaurant_id"] not in restaurant_id_set:
                errors.append(
                    f"Dish {dish_id}: restaurant ID does not exist."
                )

            if row["veg_type"].strip().lower() not in {
                "veg",
                "egg",
                "nonveg",
            }:
                errors.append(
                    f"Dish {dish_id}: invalid veg_type."
                )

        except (ValueError, TypeError, KeyError):
            errors.append(
                f"Dish {dish_id}: invalid or missing field."
            )

    if errors:
        preview = "\n".join(errors[:30])
        remaining = len(errors) - 30

        if remaining > 0:
            preview += f"\n...and {remaining} more errors."

        raise ValueError(
            f"Dataset validation failed with {len(errors)} error(s):\n"
            f"{preview}"
        )

    print(
        f"Dataset validation passed: "
        f"{len(restaurants)} restaurants, "
        f"{len(dishes)} dishes."
    )


def seed_restaurants(session, rows):
    for row in rows:
        restaurant = Restaurant(
            id=row["id"],
            name=row["name"],
            city=row["city"],
            cuisine=row["cuisine"],
            description=row.get("description"),
            lat=float(row["lat"]),
            lng=float(row["lng"]),
            rating=float(row["rating"]),
            open_hours=row.get("open_hours"),
            is_open=parse_bool(row["is_open"]),
            price_band=int(row["price_band"]),
        )

        session.merge(restaurant)

    print("Restaurants imported successfully.")


def seed_dishes(session, rows):
    for row in rows:
        allergens = [
            item.strip()
            for item in (row.get("allergens") or "").split(";")
            if item.strip()
        ]

        dish = Dish(
            id=row["id"],
            restaurant_id=row["restaurant_id"],
            name=row["name"],
            veg_type=row["veg_type"].strip().lower(),
            jain_friendly=parse_bool(row["jain_friendly"]),
            spice_level=int(row["spice_level"]),
            allergens=allergens,
            price=float(row["price"]),
            prep_minutes=int(row["prep_minutes"]),
            rating=float(row["rating"]),
        )

        session.merge(dish)

    print("Dishes imported successfully.")


def main():
    if not DATASET_DIR.exists():
        raise FileNotFoundError(
            f"Dataset folder not found: {DATASET_DIR}"
        )

    restaurants = read_csv("restaurants.csv")
    dishes = read_csv("dishes.csv")

    # Validate everything before touching the database.
    validate_dataset(restaurants, dishes)

    with Session(engine) as session:
        try:
            seed_restaurants(session, restaurants)
            seed_dishes(session, dishes)
            session.commit()

            print("Dataset seeding completed successfully!")

        except Exception:
            session.rollback()
            raise


if __name__ == "__main__":
    try:
        main()
    finally:
        engine.dispose()
