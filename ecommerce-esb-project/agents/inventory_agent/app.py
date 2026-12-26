"""Inventory Agent.

Synapse exposes this agent at /esb/agents/inventory/*. The customer-order agent
is the only caller. This agent does not touch the inventory database; it asks
the Inventory MCP server, which asks Synapse, which asks the inventory service.

/check looks up the product and then checks the requested quantity.
/reserve and /release change stock by a negative or positive delta.
"""

from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from shared.config import INVENTORY_MCP_URL
from shared.mcp_client import call_tool

app = FastAPI(title="Inventory Agent", version="1.0")


class SkuRequest(BaseModel):
    sku: str = Field(..., min_length=1)
    quantity: int = Field(..., ge=1)


def _status_from_message(message: str) -> int:
    if "(404)" in message:
        return 404
    if "(409)" in message:
        return 409
    if "(400)" in message:
        return 400
    return 502


async def _tool(name: str, arguments: dict[str, Any]) -> Any:
    try:
        return await call_tool(INVENTORY_MCP_URL, name, arguments)
    except Exception as exc:
        raise HTTPException(status_code=_status_from_message(str(exc)), detail=str(exc)) from exc


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "inventory-agent"}


@app.post("/check")
async def check(body: SkuRequest) -> dict:
    product = await _tool("get_product", {"sku": body.sku})
    availability = await _tool(
        "check_availability", {"sku": body.sku, "quantity": body.quantity}
    )
    return {
        "sku": body.sku,
        "quantity": body.quantity,
        "available": availability["available"],
        "product": product,
        "trace": [
            {"component": "inventory-agent", "tool": "get_product", "via": "inventory-mcp"},
            {
                "component": "inventory-agent",
                "tool": "check_availability",
                "via": "inventory-mcp",
                "available": availability["available"],
            },
        ],
    }


@app.post("/reserve")
async def reserve(body: SkuRequest) -> dict:
    updated = await _tool("update_stock", {"sku": body.sku, "delta": -body.quantity})
    return {
        "sku": body.sku,
        "quantity": body.quantity,
        "product": updated,
        "trace": [
            {
                "component": "inventory-agent",
                "tool": "update_stock",
                "via": "inventory-mcp",
                "delta": -body.quantity,
            }
        ],
    }


@app.post("/release")
async def release(body: SkuRequest) -> dict:
    updated = await _tool("update_stock", {"sku": body.sku, "delta": body.quantity})
    return {
        "sku": body.sku,
        "quantity": body.quantity,
        "product": updated,
        "trace": [
            {
                "component": "inventory-agent",
                "tool": "update_stock",
                "via": "inventory-mcp",
                "delta": body.quantity,
            }
        ],
    }
