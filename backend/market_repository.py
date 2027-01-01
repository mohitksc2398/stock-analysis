
import json
from datetime import datetime
from zoneinfo import ZoneInfo

from backend.database import get_connection


def register_instrument(
    symbol: str,
    company_name: str | None = None,
    series: str = "EQ",
) -> int:
    """Register an NSE instrument or return its existing ID."""

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO instruments (
                    exchange, symbol, company_name,
                    series, instrument_type
                )
                VALUES ('NSE', %s, %s, %s, 'EQUITY')
                ON CONFLICT (exchange, symbol, series)
                DO UPDATE SET
                    company_name = COALESCE(
                        EXCLUDED.company_name,
                        instruments.company_name
                    ),
                    updated_at = NOW()
                RETURNING id;
                """,
                (symbol.upper(), company_name, series),
            )

            return cursor.fetchone()[0]


def save_stock_quote(symbol: str, quote: dict) -> int:
    """Save one new NSE stock quote snapshot."""

    if not isinstance(quote, dict) or "error" in quote:
        raise ValueError(f"Invalid NSE quote response: {quote}")

    stock = quote.get("stock", quote)

    if not isinstance(stock, dict):
        raise ValueError("NSE response does not contain stock data")

    instrument_id = register_instrument(
        symbol=symbol,
        series=stock.get("series") or "EQ",
    )

    raw_payload = json.dumps(quote, default=str)

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO stock_quotes (
                    instrument_id,
                    open_price,
                    high_price,
                    low_price,
                    previous_close,
                    last_traded_price,
                    change_value,
                    change_percent,
                    volume,
                    traded_value,
                    fifty_two_week_high,
                    fifty_two_week_low,
                    change_30d_percent,
                    market_timestamp,
                    source,
                    raw_payload
                )
                VALUES (
                    %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s,
                    %s, %s, 'NSE_MCP', %s::jsonb
                )
                RETURNING id;
                """,
                (
                    instrument_id,
                    stock.get("openPrice"),
                    stock.get("highPrice"),
                    stock.get("lowPrice"),
                    stock.get("preClosePrice"),
                    stock.get("lastTradedPrice"),
                    stock.get("change"),
                    stock.get("perChange"),
                    stock.get("volume"),
                    stock.get("value"),
                    stock.get("fiftyTwoWeekHigh"),
                    stock.get("fiftyTwoWeekLow"),
                    stock.get("perChange30d"),
                    _parse_timestamp(
                        stock.get("latestTimestamp")
                        or quote.get("updatedAt")
                    ),
                    raw_payload,
                ),
            )

            return cursor.fetchone()[0]


def start_ingestion_run(
    tool_name: str,
) -> int:
    """Create a RUNNING ingestion record."""

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO data_ingestion_runs (
                    source, tool_name, status
                )
                VALUES ('NSE_MCP', %s, 'RUNNING')
                RETURNING id;
                """,
                (tool_name,),
            )

            return cursor.fetchone()[0]


def finish_ingestion_run(
    run_id: int,
    status: str,
    records_received: int = 0,
    records_inserted: int = 0,
    error_message: str | None = None,
) -> None:
    """Record the final outcome of an ingestion run."""

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE data_ingestion_runs
                SET
                    status = %s,
                    records_received = %s,
                    records_inserted = %s,
                    error_message = %s,
                    completed_at = NOW()
                WHERE id = %s;
                """,
                (
                    status,
                    records_received,
                    records_inserted,
                    error_message,
                    run_id,
                ),
            )


def _parse_timestamp(value: str | None):
    """Convert NSE timestamps into timezone-aware datetimes."""

    if not value:
        return None

    try:
        timestamp = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(
                tzinfo=ZoneInfo("Asia/Kolkata")
            )

        return timestamp

    except ValueError:
        return None
