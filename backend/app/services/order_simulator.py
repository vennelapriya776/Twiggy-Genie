
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models import Order


ORDER_STATUS_FLOW = [
    "PLACED",
    "ACCEPTED",
    "PREPARING",
    "OUT_FOR_DELIVERY",
    "DELIVERED",
]

TRANSITION_INTERVAL_SECONDS = 30


def _make_aware(value):
    if value is None:
        return None

    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)

    return value


def advance_orders(
    db: Session,
    transition_interval_seconds: int = TRANSITION_INTERVAL_SECONDS,
) -> int:
    now = datetime.now(timezone.utc)
    updated_count = 0

    active_orders = (
        db.query(Order)
        .filter(
            Order.status.in_(ORDER_STATUS_FLOW[:-1])
        )
        .with_for_update(skip_locked=True)
        .all()
    )

    try:
        for order in active_orders:
            last_update = _make_aware(
                order.updated_at or order.created_at
            )

            if last_update is None:
                continue

            elapsed_seconds = (
                now - last_update
            ).total_seconds()

            if elapsed_seconds < transition_interval_seconds:
                continue

            current_index = ORDER_STATUS_FLOW.index(
                order.status
            )

            order.status = ORDER_STATUS_FLOW[
                current_index + 1
            ]

            updated_count += 1

        if updated_count:
            db.commit()
        else:
            db.rollback()

        return updated_count

    except Exception:
        db.rollback()
        raise
