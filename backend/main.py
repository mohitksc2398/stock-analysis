
import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Body
from fastapi.responses import FileResponse

from backend import nse_client
from backend.ingestion import start_ingestion


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

ingestion_task = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global ingestion_task

    ingestion_task = await start_ingestion()
    logger.info("NSE background ingestion activated")

    yield

    if ingestion_task:
        ingestion_task.cancel()

        try:
            await ingestion_task
        except asyncio.CancelledError:
            logger.info("NSE ingestion stopped")


app = FastAPI(
    title="Stock Analysis API",
    description="NSE Market Data and Research Platform",
    version="2.0.0",
    lifespan=lifespan,
)

FRONTEND_FILE = (
    Path(__file__).parent.parent
    / "frontend"
    / "index.html"
)


@app.get("/")
def home():
    return FileResponse(FRONTEND_FILE)


# NSE MCP TOOL GATEWAY

@app.get("/api/mcp/tools")
async def discover_tools():
    try:
        return await nse_client.get_tool_catalog()
    except Exception as error:
        raise HTTPException(status_code=502, detail=str(error))


@app.get("/api/mcp/tools/{tool_name}")
async def inspect_tool(tool_name: str):
    try:
        return await nse_client.get_tool_details(tool_name)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except Exception as error:
        raise HTTPException(status_code=502, detail=str(error))


@app.post("/api/mcp/tools/{tool_name}")
async def execute_tool(
    tool_name: str,
    arguments: dict = Body(default={}),
):
    try:
        return await nse_client.call_nse_tool(
            tool_name, arguments
        )
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except Exception as error:
        raise HTTPException(status_code=502, detail=str(error))


# MARKET DATA APIs

@app.get("/api/market/indices")
async def market_indices():
    try:
        return await nse_client.get_live_indices()
    except Exception as error:
        raise HTTPException(status_code=502, detail=str(error))


@app.get("/api/market/gainers")
async def market_gainers(limit: int = 10):
    if not 1 <= limit <= 50:
        raise HTTPException(
            status_code=400,
            detail="Limit must be between 1 and 50",
        )

    try:
        return await nse_client.get_top_gainers(limit)
    except Exception as error:
        raise HTTPException(status_code=502, detail=str(error))


@app.get("/api/stocks/{symbol}")
async def stock_quote(symbol: str):
    try:
        return await nse_client.get_stock_quote(symbol)
    except Exception as error:
        raise HTTPException(status_code=502, detail=str(error))


@app.get("/api/market/breadth")
async def market_breadth():
    try:
        return await nse_client.get_market_breadth()
    except Exception as error:
        raise HTTPException(status_code=502, detail=str(error))


@app.get("/api/ingestion/status")
def ingestion_status():
    return {
        "running": (
            ingestion_task is not None
            and not ingestion_task.done()
        ),
        "watchlist": ["RELIANCE"],
        "poll_interval_seconds": 60,
    }
