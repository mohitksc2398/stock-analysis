
import asyncio
import logging

from backend import nse_client
from backend.market_repository import (
    save_stock_quote,
    start_ingestion_run,
    finish_ingestion_run,
)


logger = logging.getLogger(__name__)

# Initial watchlist. We will expand this later.
WATCHLIST = ["RELIANCE"]

# Poll every 60 seconds initially.
POLL_INTERVAL_SECONDS = 60


async def ingest_stock(symbol: str) -> None:
    """Fetch and persist one stock quote."""

    run_id = None

    try:
        run_id = await asyncio.to_thread(
            start_ingestion_run,
            "cm_get_stock_quote",
        )

        quote = await nse_client.get_stock_quote(symbol)

        if not isinstance(quote, dict) or "error" in quote:
            raise ValueError(f"Invalid NSE response: {quote}")

        await asyncio.to_thread(
            save_stock_quote,
            symbol,
            quote,
        )

        await asyncio.to_thread(
            finish_ingestion_run,
            run_id,
            "SUCCESS",
            1,
            1,
            None,
        )

        logger.info("Successfully ingested %s", symbol)

    except Exception as error:
        logger.exception("Failed to ingest %s", symbol)

        if run_id is not None:
            try:
                await asyncio.to_thread(
                    finish_ingestion_run,
                    run_id,
                    "FAILED",
                    0,
                    0,
                    str(error),
                )
            except Exception:
                logger.exception(
                    "Could not update ingestion run for %s",
                    symbol,
                )


async def ingestion_loop() -> None:
    """Continuously ingest stocks at the configured interval."""

    logger.info("NSE ingestion service started")

    while True:
        for symbol in WATCHLIST:
            await ingest_stock(symbol)

        logger.info(
            "Next ingestion cycle in %s seconds",
            POLL_INTERVAL_SECONDS,
        )

        await asyncio.sleep(POLL_INTERVAL_SECONDS)


async def start_ingestion() -> asyncio.Task:
    """Start the background ingestion task."""

    return asyncio.create_task(ingestion_loop())
