"""Scheduled NSE quote ingestion. Run separately via backend.worker."""
import asyncio
import logging

from backend import nse_client
from backend.market_repository import (
    finish_ingestion_run,
    save_stock_quote,
    start_ingestion_run,
)

logger = logging.getLogger(__name__)

# Keep the first rollout intentionally small. Expand only after verifying
# NSE rate limits, tool response quality and database write performance.
WATCHLIST = ["RELIANCE"]
POLL_INTERVAL_SECONDS = 60
MAX_ATTEMPTS = 3
INITIAL_RETRY_DELAY_SECONDS = 2


async def ingest_stock(symbol: str) -> bool:
    """Fetch one quote with bounded retries; return whether it was stored."""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        run_id = None
        try:
            run_id = await asyncio.to_thread(
                start_ingestion_run, "cm_get_stock_quote"
            )
            quote = await nse_client.get_stock_quote(symbol)

            if not isinstance(quote, dict) or "error" in quote:
                raise ValueError("NSE returned an invalid stock quote payload")

            inserted_id = await asyncio.to_thread(
                save_stock_quote, symbol, quote
            )
            await asyncio.to_thread(
                finish_ingestion_run,
                run_id,
                "SUCCESS",
                1,
                1 if inserted_id is not None else 0,
                None,
            )

            if inserted_id is None:
                logger.info(
                    "%s: source observation already stored; duplicate skipped",
                    symbol,
                )
                return False

            logger.info("%s: new NSE observation stored (id=%s)", symbol, inserted_id)
            return True

        except asyncio.CancelledError:
            if run_id is not None:
                await asyncio.to_thread(
                    finish_ingestion_run, run_id, "FAILED", 0, 0,
                    "Worker cancelled",
                )
            raise
        except Exception as error:
            logger.exception(
                "NSE ingestion failed for %s (attempt %s/%s)",
                symbol, attempt, MAX_ATTEMPTS,
            )
            if run_id is not None:
                try:
                    await asyncio.to_thread(
                        finish_ingestion_run,
                        run_id,
                        "FAILED",
                        0,
                        0,
                        str(error)[:2000],
                    )
                except Exception:
                    logger.exception("Could not update ingestion run %s", run_id)

            if attempt < MAX_ATTEMPTS:
                delay = INITIAL_RETRY_DELAY_SECONDS * (2 ** (attempt - 1))
                await asyncio.sleep(delay)

    return False


async def ingestion_loop() -> None:
    """Run recurring ingestion; wait interval after each complete cycle."""
    logger.info(
        "NSE ingestion loop started: watchlist=%s interval=%ss",
        WATCHLIST,
        POLL_INTERVAL_SECONDS,
    )
    while True:
        for symbol in WATCHLIST:
            await ingest_stock(symbol)

        await asyncio.sleep(POLL_INTERVAL_SECONDS)
