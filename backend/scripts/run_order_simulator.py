
import sys
import time
import logging
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = PROJECT_ROOT / "backend"

sys.path.insert(0, str(BACKEND_DIR))

from app.db.session import SessionLocal
from app.services.order_simulator import advance_orders


POLL_INTERVAL_SECONDS = 10


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger("twiggy.order_simulator")


def run_simulator():
    logger.info("Twiggy Genie order simulator started.")

    while True:
        db = SessionLocal()

        try:
            updated_count = advance_orders(db)

            if updated_count:
                logger.info(
                    "Advanced %s order(s) to their next status.",
                    updated_count,
                )

        except Exception:
            logger.exception(
                "Order simulator encountered an error."
            )

        finally:
            db.close()

        time.sleep(POLL_INTERVAL_SECONDS)


if __name__ == "__main__":
    try:
        run_simulator()
    except KeyboardInterrupt:
        logger.info("Order simulator stopped.")
