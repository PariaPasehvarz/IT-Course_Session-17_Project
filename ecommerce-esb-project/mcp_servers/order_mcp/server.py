"""Order MCP server.

The Customer Order Agent creates and updates orders only through these tools.
Each tool calls Apache Synapse, which routes to the order FastAPI service.
"""

import httpx
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from shared.config import ESB_BASE_URL, ORDER_MCP_PORT

mcp = MCPServer("orders")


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
def create_order(customer_name: str, sku: str, quantity: int, unit_price: float) -> dict:
    """Create a PENDING order. Status changes are a separate tool call."""
    return _esb(
        "POST",
        "/esb/orders",
        json_body={
            "customer_name": customer_name,
            "sku": sku,
            "quantity": quantity,
            "unit_price": unit_price,
        },
    )


@mcp.tool()
def get_order(order_id: str) -> dict:
    """Retrieve one order by id."""
    return _esb("GET", f"/esb/orders/{order_id}")


@mcp.tool()
def update_order_status(order_id: str, status: str) -> dict:
    """Set an order to PENDING, CONFIRMED, or CANCELLED."""
    return _esb("POST", f"/esb/orders/{order_id}/status", json_body={"status": status})


if __name__ == "__main__":
    mcp.run(
        transport="streamable-http",
        host="127.0.0.1",
        port=ORDER_MCP_PORT,
        json_response=True,
    )
