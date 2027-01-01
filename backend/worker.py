"""Standalone NSE market-data ingestion worker.

Run with: python -m backend.worker
The PostgreSQL session advisory lock prevents a second worker from
starting another ingestion loop.
"""
import asyncio
import logging

from backend.database import get_connection
from backend.ingestion import ingestion_loop

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# Stable application-specific PostgreSQL advisory-lock key.
INGESTION_LOCK_KEY = 731_904_221


async def main() -> None:
    connection = get_connection()
    connection.autocommit = True

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT pg_try_advisory_lock(%s)",
                (INGESTION_LOCK_KEY,),
            )
            acquired = cursor.fetchone()[0]

        if not acquired:
            logger.error(
                "Another NSE ingestion worker already holds the lock. Exiting."
            )
            return

        logger.info("NSE ingestion worker started; database lock acquired.")
        await ingestion_loop()
    finally:
        try:
            if not connection.closed:
                with connection.cursor() as cursor:
                    cursor.execute(
                        "SELECT pg_advisory_unlock(%s)",
                        (INGESTION_LOCK_KEY,),
                    )
        finally:
            connection.close()
            logger.info("NSE ingestion worker stopped; database lock released.")


if __name__ == "__main__":
    asyncio.run(main())
