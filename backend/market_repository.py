import hashlib
import json
from datetime import datetime
from zoneinfo import ZoneInfo

from backend.database import get_connection


def get_stock_history(symbol: str, limit: int = 100) -> dict | None:
    """Return stored quote history for an NSE symbol, or None if unknown."""
    normalized_symbol = symbol.strip().upper()

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, company_name
                FROM instruments
                WHERE exchange = 'NSE' AND symbol = %s
                ORDER BY id
                LIMIT 1;
                """,
                (normalized_symbol,),
            )
            instrument = cursor.fetchone()
            if instrument is None:
                return None

            instrument_id, company_name = instrument
            cursor.execute(
                """
                SELECT
                    market_timestamp,
                    retrieved_at,
                    open_price,
                    high_price,
                    low_price,
                    previous_close,
                    last_traded_price,
                    change_value,
                    change_percent,
                    volume,
                    traded_value,
                    source
                FROM stock_quotes
                WHERE instrument_id = %s
                ORDER BY market_timestamp ASC NULLS LAST,
                         retrieved_at ASC,
                         id ASC
                LIMIT %s;
                """,
                (instrument_id, limit),
            )
            rows = cursor.fetchall()

    field_names = (
        "market_timestamp",
        "retrieved_at",
        "open_price",
        "high_price",
        "low_price",
        "previous_close",
        "last_traded_price",
        "change_value",
        "change_percent",
        "volume",
        "traded_value",
        "source",
    )
    observations = [dict(zip(field_names, row)) for row in rows]
    market_timestamps = [
        row["market_timestamp"]
        for row in observations
        if row["market_timestamp"] is not None
    ]

    return {
        "summary": {
            "symbol": normalized_symbol,
            "company_name": company_name,
            "observation_count": len(observations),
            "earliest_market_timestamp": (
                min(market_timestamps) if market_timestamps else None
            ),
            "latest_market_timestamp": (
                max(market_timestamps) if market_timestamps else None
            ),
            "latest_stored_price": (
                observations[-1]["last_traded_price"] if observations else None
            ),
        },
        "observations": observations,
    }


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


def save_stock_quote(symbol: str, quote: dict) -> int | None:
    """Save a quote; return None when this source observation already exists.

    Existing historical rows are not modified. New rows are deduplicated
    only when NSE supplies a source timestamp.
    """
    if not isinstance(quote, dict) or "error" in quote:
        raise ValueError(f"Invalid NSE quote response: {quote}")

    stock = quote.get("stock", quote)
    if not isinstance(stock, dict):
        raise ValueError("NSE response does not contain stock data")

    symbol = symbol.strip().upper()
    instrument_id = register_instrument(
        symbol=symbol,
        series=stock.get("series") or "EQ",
    )
    market_timestamp = _parse_timestamp(
        stock.get("latestTimestamp") or quote.get("updatedAt")
    )

    observation_key = None
    if market_timestamp is not None:
        key_material = "|".join((
            symbol,
            market_timestamp.isoformat(),
            "NSE_MCP",
        ))
        observation_key = hashlib.sha256(
            key_material.encode("utf-8")
        ).hexdigest()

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
                    raw_payload,
                    source_observation_key
                )
                VALUES (
                    %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s,
                    %s, %s, 'NSE_MCP', %s::jsonb, %s
                )
                ON CONFLICT (source, source_observation_key)
                    WHERE source_observation_key IS NOT NULL
                DO NOTHING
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
                    market_timestamp,
                    raw_payload,
                    observation_key,
                ),
            )
            inserted = cursor.fetchone()
            return inserted[0] if inserted else None


def start_ingestion_run(tool_name: str) -> int:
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
    except (TypeError, ValueError):
        return None
