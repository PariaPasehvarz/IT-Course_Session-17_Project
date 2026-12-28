"""Order REST service.

Synapse routes /esb/orders/* to this process. Orders are created as PENDING.
The customer-order agent moves them to CONFIRMED or CANCELLED after inventory
responds. This service does not know about stock; that separation is the point
of the two backend services.
"""

from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from shared.json_store import JsonStore

ROOT = Path(__file__).resolve().parents[2]
store = JsonStore(ROOT / "data" / "orders.json", {"next_id": 1, "orders": []})

ALLOWED_STATUS = {"PENDING", "CONFIRMED", "CANCELLED"}

app = FastAPI(title="Order Service", version="1.0")


class OrderCreate(BaseModel):
    customer_name: str = Field(..., min_length=1)
    sku: str = Field(..., min_length=1)
    quantity: int = Field(..., ge=1)
    unit_price: float = Field(..., ge=0)


class StatusChange(BaseModel):
    status: str


def _find(data: dict, order_id: str) -> dict:
    for order in data["orders"]:
        if order["id"] == order_id:
            return order
    raise HTTPException(status_code=404, detail=f"Order {order_id} not found")


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "orders"}


@app.get("/orders")
def list_orders() -> dict:
    return store.read()


@app.post("/orders")
def create_order(body: OrderCreate) -> dict:
    def mutate(data: dict) -> dict:
        order_id = f"ORD-{data['next_id']:04d}"
        data["next_id"] += 1
        order = {
            "id": order_id,
            "customer_name": body.customer_name,
            "sku": body.sku,
            "quantity": body.quantity,
            "unit_price": body.unit_price,
            "status": "PENDING",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        data["orders"].append(order)
        return order

    return store.update(mutate)


@app.get("/orders/{order_id}")
def get_order(order_id: str) -> dict:
    return _find(store.read(), order_id)


@app.post("/orders/{order_id}/status")
def update_status(order_id: str, body: StatusChange) -> dict:
    status = body.status.upper()
    if status not in ALLOWED_STATUS:
        raise HTTPException(
            status_code=400,
            detail=f"status must be one of {sorted(ALLOWED_STATUS)}",
        )

    def mutate(data: dict) -> dict:
        order = _find(data, order_id)
        order["status"] = status
        return dict(order)

    return store.update(mutate)
