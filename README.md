# Stock Analysis API

FastAPI service and React + Vite dashboard for NSE market data. Historical stock research reads stored observations from PostgreSQL; it does not fetch history from NSE.

## Run the application

Start the API from the repository root:

```bash
python -m uvicorn backend.main:app --reload
```

For React development, in another terminal:

```bash
cd frontend/react
npm install
npm run dev
```

Open `http://127.0.0.1:5173`. Vite proxies `/api` requests to the FastAPI server on port 8000. The original `frontend/index.html` remains the backend-served fallback until a React production build exists.

To build React for serving through FastAPI:

```bash
cd frontend/react
npm run build
```

Restart FastAPI after building. It serves the React build at `/` when `frontend/react/dist` exists and serves the original static dashboard when it does not.

## Historical stock API

`GET /api/stocks/{symbol}/history` returns stored rows from `stock_quotes` for an NSE instrument. `limit` defaults to 100 and must be between 1 and 500. Returned observations are ordered by market timestamp from oldest to newest (rows without a market timestamp come last).

```bash
curl "http://127.0.0.1:8000/api/stocks/RELIANCE/history?limit=100"
```

Example response:

```json
{
  "summary": {
    "symbol": "RELIANCE",
    "company_name": "Reliance Industries Ltd",
    "observation_count": 2,
    "earliest_market_timestamp": "2026-12-30T10:00:00+05:30",
    "latest_market_timestamp": "2026-12-31T10:00:00+05:30",
    "latest_stored_price": "1500.0000"
  },
  "observations": [
    {
      "market_timestamp": "2026-12-30T10:00:00+05:30",
      "retrieved_at": "2026-12-30T10:00:04+05:30",
      "open_price": "1480.0000",
      "high_price": "1510.0000",
      "low_price": "1475.0000",
      "previous_close": "1470.0000",
      "last_traded_price": "1490.0000",
      "change_value": "20.0000",
      "change_percent": "1.3600",
      "volume": 120000,
      "traded_value": "178800000.0000",
      "source": "NSE_MCP"
    },
    {
      "market_timestamp": "2026-12-31T10:00:00+05:30",
      "retrieved_at": "2026-12-31T10:00:04+05:30",
      "open_price": "1492.0000",
      "high_price": "1515.0000",
      "low_price": "1488.0000",
      "previous_close": "1490.0000",
      "last_traded_price": "1500.0000",
      "change_value": "10.0000",
      "change_percent": "0.6700",
      "volume": 98000,
      "traded_value": "147000000.0000",
      "source": "NSE_MCP"
    }
  ]
}
```

Unknown symbols and known instruments without stored quote observations return `404`. Invalid limits return `422`.

## Run tests

```bash
python -m unittest discover -s tests -v
```
