"""Inventory MCP server.

Tools are the only inventory operations the Inventory Agent is allowed to use.
Every tool calls Apache Synapse, which routes the REST call to the inventory
FastAPI service.
"""

import httpx
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from shared.config import ESB_BASE_URL, INVENTORY_MCP_PORT

mcp = MCPServer("inventory")


def _esb(method: str, path: str, *, json_body: dict | None = None) -> dict:
    response = httpx.request(method, f"{ESB_BASE_URL}{path}", json=json_body, timeout=20.0)
    if response.status_code >= 400:
        detail: object = response.text
        try:
            detail = response.json().get("detail", response.text)
        except Exception:
            pass
        raise ToolError(f"{method} {path} failed ({response.status_code}): {detail}")
    return response.json()


@mcp.tool()
def get_product(sku: str) -> dict:
    """Retrieve product details (name, price, stock) for a SKU."""
    return _esb("GET", f"/esb/inventory/products/{sku}")


@mcp.tool()
def check_availability(sku: str, quantity: int) -> dict:
    """Check whether `quantity` units of `sku` are in stock."""
    return _esb("GET", f"/esb/inventory/products/{sku}/availability/{quantity}")


@mcp.tool()
def update_stock(sku: str, delta: int) -> dict:
    """Change on-hand stock. Use a negative delta to reserve units."""
    return _esb("POST", f"/esb/inventory/products/{sku}/stock", json_body={"delta": delta})


if __name__ == "__main__":
    mcp.run(
        transport="streamable-http",
        host="127.0.0.1",
        port=INVENTORY_MCP_PORT,
        json_response=True,
    )
