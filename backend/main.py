import logging
from pathlib import Path
from typing import Annotated

from fastapi import Body, FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend import nse_client
from backend.market_repository import get_stock_history

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Stock Analysis API",
    description="NSE Market Data and Research Platform",
    version="2.1.0",
)

FRONTEND_FILE = Path(__file__).parent.parent / "frontend" / "index.html"
REACT_DIST_DIR = Path(__file__).parent.parent / "frontend" / "react" / "dist"

if REACT_DIST_DIR.is_dir():
    app.mount(
        "/assets",
        StaticFiles(directory=REACT_DIST_DIR / "assets"),
        name="react-assets",
    )


@app.get("/")
def home():
    react_index = REACT_DIST_DIR / "index.html"
    return FileResponse(react_index if react_index.is_file() else FRONTEND_FILE)


# NSE MCP TOOL GATEWAY
@app.get("/api/mcp/tools")
async def discover_tools():
    try:
        return await nse_client.get_tool_catalog()
    except Exception:
        logger.exception("NSE MCP tool discovery failed")
        raise HTTPException(status_code=502, detail="NSE MCP tool discovery failed")


@app.get("/api/mcp/tools/{tool_name}")
async def inspect_tool(tool_name: str):
    try:
        return await nse_client.get_tool_details(tool_name)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except Exception:
        logger.exception("NSE MCP tool inspection failed")
        raise HTTPException(status_code=502, detail="NSE MCP tool inspection failed")


@app.post("/api/mcp/tools/{tool_name}")
async def execute_tool(tool_name: str, arguments: dict = Body(default={})):
    # This generic gateway is intended for local development only.
    # Add a reviewed read-only tool allowlist and authentication before
    # exposing the API to an untrusted network.
    try:
        return await nse_client.call_nse_tool(tool_name, arguments)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except Exception:
        logger.exception("NSE MCP tool execution failed: %s", tool_name)
        raise HTTPException(status_code=502, detail="NSE MCP tool execution failed")


# MARKET DATA APIs
@app.get("/api/market/indices")
async def market_indices():
    try:
        return await nse_client.get_live_indices()
    except Exception:
        logger.exception("NSE index retrieval failed")
        raise HTTPException(status_code=502, detail="NSE index data unavailable")


@app.get("/api/market/gainers")
async def market_gainers(limit: int = 10):
    if not 1 <= limit <= 50:
        raise HTTPException(status_code=400, detail="Limit must be between 1 and 50")
    try:
        return await nse_client.get_top_gainers(limit)
    except Exception:
        logger.exception("NSE gainers retrieval failed")
        raise HTTPException(status_code=502, detail="NSE gainers data unavailable")


@app.get("/api/stocks/{symbol}")
async def stock_quote(symbol: str):
    try:
        return await nse_client.get_stock_quote(symbol)
    except Exception:
        logger.exception("NSE stock quote retrieval failed: %s", symbol)
        raise HTTPException(status_code=502, detail="NSE stock quote unavailable")


@app.get("/api/stocks/{symbol}/history")
def stock_history(
    symbol: str,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
):
    try:
        history = get_stock_history(symbol, limit)
    except Exception:
        logger.exception("Historical stock lookup failed: %s", symbol)
        raise HTTPException(
            status_code=500,
            detail="Historical stock data unavailable",
        )

    if history is None:
        raise HTTPException(
            status_code=404,
            detail=f"NSE symbol {symbol.strip().upper()} was not found",
        )
    if not history["observations"]:
        raise HTTPException(
            status_code=404,
            detail=f"No historical observations found for {symbol.strip().upper()}",
        )

    return history


@app.get("/api/market/breadth")
async def market_breadth():
    try:
        return await nse_client.get_market_breadth()
    except Exception:
        logger.exception("NSE market breadth retrieval failed")
        raise HTTPException(status_code=502, detail="NSE market breadth unavailable")


@app.get("/api/ingestion/status")
def ingestion_status():
    return {
        "mode": "separate_worker",
        "worker_command": "python -m backend.worker",
        "single_instance_protection": "PostgreSQL session advisory lock",
        "watchlist": ["RELIANCE"],
        "poll_interval_seconds": 60,
        "status_note": "Worker status is not inferred from the API process.",
    }
