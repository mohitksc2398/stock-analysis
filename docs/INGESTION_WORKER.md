# NSE ingestion worker

The API and the recurring ingestion worker are separate processes.

## One-time database migration

Run from the project root in PowerShell:

```powershell
Get-Content .\database\migrations\001_stock_quote_observation_dedup.sql |
  docker exec -i stock-analysis-db psql -U stock_admin -d stock_analysis
```

This migration adds a nullable source-observation key and a partial unique index. Existing quote rows are retained unchanged. Only new rows with a source timestamp receive a deduplication key.

## Start the API

```powershell
uvicorn backend.main:app --reload
```

## Start the ingestion worker

Open a second terminal, activate the same virtual environment, and run:

```powershell
python -m backend.worker
```

The worker acquires a PostgreSQL session advisory lock. A second worker instance exits rather than starting another polling loop.

## Current safe rollout settings

- Initial watchlist: RELIANCE only.
- Poll interval: 60 seconds after each completed cycle.
- Maximum attempts per symbol: 3.
- Retry delays: 2 seconds, then 4 seconds.
- A repeated source timestamp is skipped for future inserts.
- Existing historical rows are not deleted or rewritten.

Expand the watchlist only after confirming the applicable NSE tool limits and response quality. The polling interval is an application setting, not a claim about NSE's guaranteed update frequency.

## Important

The worker is not started by FastAPI. Run it as a separate process. The API's `/api/ingestion/status` endpoint explains this operating mode; it does not falsely report the API process as proof that the worker is alive.

The generic MCP execution endpoint remains a local-development facility. Do not expose it publicly until a reviewed read-only tool allowlist and authentication/authorization are implemented.
