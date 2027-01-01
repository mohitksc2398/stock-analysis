
import json
from datetime import date

from mcp import Client


CM_SERVER = "https://mcp.nseindia.in/cmmkt/mcp"
BHAVCOPY_SERVER = "https://mcp.nseindia.in/bhavcopy/cm/mcp"

SERVERS = {
    "cm_market_live": CM_SERVER,
    "bhavcopy": BHAVCOPY_SERVER,
}


def to_plain(value):
    """Convert SDK objects into ordinary Python data."""

    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")

    if isinstance(value, dict):
        return {
            key: to_plain(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [to_plain(item) for item in value]

    return value


def parse_result(result):
    """Convert an MCP tool response into Python data."""

    if result.is_error:
        raise RuntimeError(str(result.content))

    structured = getattr(result, "structured_content", None)

    if structured is not None:
        return to_plain(structured)

    content = []

    for item in result.content:
        item_text = getattr(item, "text", None)

        if item_text:
            try:
                content.append(json.loads(item_text))
            except json.JSONDecodeError:
                content.append(item_text)

    if len(content) == 1:
        return content[0]

    return content


async def discover_server_tools(server_name, server_url):
    """Discover every tool exposed by one NSE MCP server."""

    async with Client(server_url) as client:
        result = await client.list_tools()

        tools = []

        for tool in result.tools:
            schema = getattr(tool, "input_schema", None)

            if schema is None:
                schema = getattr(tool, "inputSchema", {})

            tools.append({
                "name": tool.name,
                "description": getattr(tool, "description", None),
                "server": server_name,
                "input_schema": to_plain(schema or {}),
            })

        return tools


async def discover_all_tools():
    """Discover tools across both official NSE MCP servers."""

    all_tools = []

    for server_name, server_url in SERVERS.items():
        tools = await discover_server_tools(
            server_name,
            server_url,
        )
        all_tools.extend(tools)

    return all_tools


async def get_tool_catalog():
    """Return the complete NSE tool catalogue."""

    tools = await discover_all_tools()

    return {
        "total_tools": len(tools),
        "servers": {
            "cm_market_live": sum(
                tool["server"] == "cm_market_live"
                for tool in tools
            ),
            "bhavcopy": sum(
                tool["server"] == "bhavcopy"
                for tool in tools
            ),
        },
        "tools": tools,
    }


async def get_tool_details(tool_name):
    """Find a tool and return its actual input schema."""

    tools = await discover_all_tools()

    for tool in tools:
        if tool["name"] == tool_name:
            return tool

    raise ValueError(
        f"NSE MCP tool not found: {tool_name}"
    )


async def call_nse_tool(tool_name, arguments=None):
    """Execute any discovered NSE MCP tool."""

    arguments = arguments or {}

    tool = await get_tool_details(tool_name)

    server_name = tool["server"]
    server_url = SERVERS[server_name]

    async with Client(server_url) as client:
        result = await client.call_tool(
            tool_name,
            arguments,
        )

        return parse_result(result)


# --------------------------------------------------
# CONVENIENCE FUNCTIONS
# These preserve compatibility with our existing API.
# --------------------------------------------------

async def get_live_indices():
    return await call_nse_tool(
        "cm_get_live_indices",
        {
            "group": "all",
            "nameFilter": "",
        },
    )


async def get_stock_quote(symbol):
    return await call_nse_tool(
        "cm_get_stock_quote",
        {
            "symbol": symbol.strip().upper(),
        },
    )


async def get_top_gainers(limit=10):
    return await call_nse_tool(
        "nse_get_gainers",
        {
            "limit": limit,
        },
    )


async def get_market_breadth(target_date=None):
    return await call_nse_tool(
        "get_market_breadth",
        {
            "date": target_date or date.today().isoformat(),
        },
    )


if __name__ == "__main__":

    import asyncio

    async def main():
        print("Discovering all NSE MCP tools...")

        catalog = await get_tool_catalog()

        print(json.dumps(
            catalog,
            indent=2,
            default=str,
        ))

    asyncio.run(main())
