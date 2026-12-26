"""Customer Order Agent.

Receives the customer's purchase request and runs the workflow:

1. Ask the Inventory Agent, through Synapse, whether the SKU can be fulfilled.
2. If not, stop. No order is written.
3. Create a PENDING order through the Order MCP server.
4. Ask the Inventory Agent to reserve the units.
5. Mark the order CONFIRMED.
6. Read the order back through the Order MCP server.

If reservation fails, the pending order is CANCELLED.
If confirmation fails after a successful reservation, the units are released
and the order is CANCELLED. The two backend services do not share a
transaction; these steps are the compensating actions.

Set LLM_BASE_URL to an OpenAI-compatible API (for example a local Ollama
server) to let a model choose the same tools. With that variable unset, a
fixed policy runs the steps above so the demo works with no API key.
"""

import json
import os
from typing import Any

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from shared.config import ORDER_MCP_URL
from shared.esb import esb_request
from shared.mcp_client import call_tool

app = FastAPI(title="Customer Order Agent", version="1.0")


class Purchase(BaseModel):
    customer_name: str = Field(..., min_length=1)
    sku: str = Field(..., min_length=1)
    quantity: int = Field(..., ge=1)


def _http_error(exc: Exception) -> HTTPException:
    status = getattr(exc, "status_code", 502)
    return HTTPException(status_code=status, detail=str(exc))


async def _order_tool(name: str, arguments: dict[str, Any]) -> Any:
    try:
        return await call_tool(ORDER_MCP_URL, name, arguments)
    except Exception as exc:
        raise RuntimeError(str(exc)) from exc


def _inventory(path: str, body: dict) -> dict:
    return esb_request("POST", path, json_body=body)


async def scripted_purchase(body: Purchase) -> dict:
    """Fixed workflow. The trace lists each hop so the ESB path is visible."""
    trace: list[dict[str, Any]] = []
    payload = {"sku": body.sku, "quantity": body.quantity}

    try:
        check = _inventory("/esb/agents/inventory/check", payload)
    except RuntimeError as exc:
        raise _http_error(exc) from exc
    trace.append(
        {
            "component": "customer-order-agent",
            "action": "check_inventory",
            "via": "synapse -> inventory-agent",
        }
    )
    trace.extend(check.get("trace", []))

    if not check["available"]:
        return {
            "status": "REJECTED",
            "reason": f"Only {check['product']['stock']} unit(s) of {body.sku} are in stock",
            "product": check["product"],
            "trace": trace,
        }

    try:
        order = await _order_tool(
            "create_order",
            {
                "customer_name": body.customer_name,
                "sku": body.sku,
                "quantity": body.quantity,
                "unit_price": check["product"]["price"],
            },
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    trace.append(
        {
            "component": "customer-order-agent",
            "action": "create_order",
            "via": "order-mcp",
            "order_id": order["id"],
            "status": order["status"],
        }
    )

    try:
        reserve = _inventory("/esb/agents/inventory/reserve", payload)
    except RuntimeError as exc:
        cancelled = await _order_tool(
            "update_order_status", {"order_id": order["id"], "status": "CANCELLED"}
        )
        trace.append(
            {
                "component": "customer-order-agent",
                "action": "compensate_cancel_order",
                "via": "order-mcp",
                "order_id": cancelled["id"],
                "status": cancelled["status"],
                "reason": str(exc),
            }
        )
        raise HTTPException(status_code=409, detail={"reason": str(exc), "order": cancelled, "trace": trace})

    trace.append(
        {"component": "customer-order-agent", "action": "reserve_stock", "via": "synapse -> inventory-agent"}
    )
    trace.extend(reserve.get("trace", []))

    try:
        confirmed = await _order_tool(
            "update_order_status", {"order_id": order["id"], "status": "CONFIRMED"}
        )
    except Exception as exc:
        released = _inventory("/esb/agents/inventory/release", payload)
        cancelled = await _order_tool(
            "update_order_status", {"order_id": order["id"], "status": "CANCELLED"}
        )
        trace.append(
            {
                "component": "customer-order-agent",
                "action": "compensate_release_and_cancel",
                "via": "synapse + order-mcp",
                "reason": str(exc),
            }
        )
        trace.extend(released.get("trace", []))
        raise HTTPException(
            status_code=502,
            detail={"reason": str(exc), "order": cancelled, "trace": trace},
        ) from exc

    trace.append(
        {
            "component": "customer-order-agent",
            "action": "update_order_status",
            "via": "order-mcp",
            "status": confirmed["status"],
        }
    )
    final_order = await _order_tool("get_order", {"order_id": order["id"]})
    trace.append(
        {
            "component": "customer-order-agent",
            "action": "get_order",
            "via": "order-mcp",
            "order_id": final_order["id"],
        }
    )
    return {"status": "CONFIRMED", "order": final_order, "trace": trace}


TOOL_SPEC = [
    {
        "type": "function",
        "function": {
            "name": "check_inventory",
            "description": "Ask the inventory agent if the SKU has enough stock.",
            "parameters": {
                "type": "object",
                "properties": {
                    "sku": {"type": "string"},
                    "quantity": {"type": "integer"},
                },
                "required": ["sku", "quantity"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_order",
            "description": "Create a PENDING order.",
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_name": {"type": "string"},
                    "sku": {"type": "string"},
                    "quantity": {"type": "integer"},
                    "unit_price": {"type": "number"},
                },
                "required": ["customer_name", "sku", "quantity", "unit_price"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "reserve_stock",
            "description": "Reserve units after the order exists.",
            "parameters": {
                "type": "object",
                "properties": {
                    "sku": {"type": "string"},
                    "quantity": {"type": "integer"},
                },
                "required": ["sku", "quantity"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "release_stock",
            "description": "Return reserved units when the order must be cancelled.",
            "parameters": {
                "type": "object",
                "properties": {
                    "sku": {"type": "string"},
                    "quantity": {"type": "integer"},
                },
                "required": ["sku", "quantity"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_order_status",
            "description": "Set the order status to CONFIRMED or CANCELLED.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {"type": "string"},
                    "status": {"type": "string"},
                },
                "required": ["order_id", "status"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_order",
            "description": "Read the current order.",
            "parameters": {
                "type": "object",
                "properties": {"order_id": {"type": "string"}},
                "required": ["order_id"],
            },
        },
    },
]


async def llm_purchase(body: Purchase) -> dict:
    """Same tools as the scripted policy, chosen by an OpenAI-compatible model."""
    base = os.environ["LLM_BASE_URL"].rstrip("/")
    model = os.environ.get("LLM_MODEL", "gpt-4o-mini")
    key = os.environ.get("LLM_API_KEY", "local")
    trace: list[dict[str, Any]] = []
    messages: list[dict[str, Any]] = [
        {
            "role": "system",
            "content": (
                "You coordinate one e-commerce purchase. "
                "Call check_inventory first. If available is false, stop and explain the rejection. "
                "If it is true, create_order as PENDING, reserve_stock, update_order_status to "
                "CONFIRMED, then get_order. If reserve_stock fails, update_order_status to CANCELLED. "
                "Do not invent stock or prices; use tool results only."
            ),
        },
        {
            "role": "user",
            "content": (
                f"Customer {body.customer_name} wants {body.quantity} unit(s) of {body.sku}."
            ),
        },
    ]

    async with httpx.AsyncClient(timeout=60.0) as client:
        for _ in range(8):
            response = await client.post(
                f"{base}/chat/completions",
                headers={"Authorization": f"Bearer {key}"},
                json={"model": model, "messages": messages, "tools": TOOL_SPEC},
            )
            response.raise_for_status()
            message = response.json()["choices"][0]["message"]
            messages.append(message)
            tool_calls = message.get("tool_calls") or []
            if not tool_calls:
                return {"status": "COMPLETED", "message": message.get("content"), "trace": trace}
            for call in tool_calls:
                name = call["function"]["name"]
                raw_args = call["function"]["arguments"]
                args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
                output = await _dispatch_tool(name, args, trace)
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call["id"],
                        "content": json.dumps(output),
                    }
                )
    raise HTTPException(status_code=502, detail={"reason": "LLM stopped after 8 steps", "trace": trace})


async def _dispatch_tool(name: str, args: dict[str, Any], trace: list[dict[str, Any]]) -> dict[str, Any]:
    try:
        if name == "check_inventory":
            result = _inventory("/esb/agents/inventory/check", args)
        elif name == "reserve_stock":
            result = _inventory("/esb/agents/inventory/reserve", args)
        elif name == "release_stock":
            result = _inventory("/esb/agents/inventory/release", args)
        elif name == "create_order":
            result = await _order_tool("create_order", args)
        elif name == "get_order":
            result = await _order_tool("get_order", args)
        elif name == "update_order_status":
            result = await _order_tool("update_order_status", args)
        else:
            result = {"error": f"unknown tool {name}"}
    except Exception as exc:
        result = {"error": str(exc)}
    trace.append({"component": "customer-order-agent", "action": name, "via": "llm-tool", "ok": "error" not in result})
    if isinstance(result, dict) and "trace" in result:
        trace.extend(result["trace"])
    return result


@app.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "service": "customer-order-agent",
        "mode": "llm" if os.environ.get("LLM_BASE_URL") else "scripted",
    }


@app.post("/purchase")
async def purchase(body: Purchase) -> dict:
    if os.environ.get("LLM_BASE_URL"):
        return await llm_purchase(body)
    return await scripted_purchase(body)
