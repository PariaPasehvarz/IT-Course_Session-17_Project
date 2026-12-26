"""Inventory REST service.

Synapse routes /esb/inventory/* to this process. MCP tools never import
this module; they call the bus over HTTP, and the bus forwards here.

Stock changes are the authoritative check. A positive delta returns units.
A negative delta (a reservation) is rejected when it would make stock negative.
"""

from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from shared.json_store import JsonStore

ROOT = Path(__file__).resolve().parents[2]
store = JsonStore(ROOT / "data" / "inventory.json", {"products": []})

app = FastAPI(title="Inventory Service", version="1.0")


class StockChange(BaseModel):
    delta: int = Field(..., description="Negative to reserve, positive to release")


def _find(data: dict, sku: str) -> dict:
    for product in data["products"]:
        if product["sku"] == sku:
            return product
    raise HTTPException(status_code=404, detail=f"Product {sku} not found")


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "inventory"}


@app.get("/products")
def list_products() -> dict:
    return store.read()


@app.get("/products/{sku}")
def get_product(sku: str) -> dict:
    return _find(store.read(), sku)


@app.get("/products/{sku}/availability/{quantity}")
def check_availability(sku: str, quantity: int) -> dict:
    if quantity < 1:
        raise HTTPException(status_code=400, detail="quantity must be at least 1")
    product = _find(store.read(), sku)
    return {
        "sku": product["sku"],
        "name": product["name"],
        "price": product["price"],
        "stock": product["stock"],
        "requested_qty": quantity,
        "available": product["stock"] >= quantity,
    }


@app.post("/products/{sku}/stock")
def update_stock(sku: str, change: StockChange) -> dict:
    def mutate(data: dict) -> dict:
        product = _find(data, sku)
        new_stock = product["stock"] + change.delta
        if new_stock < 0:
            raise HTTPException(
                status_code=409,
                detail=f"Insufficient stock for {sku}: have {product['stock']}, delta {change.delta}",
            )
        product["stock"] = new_stock
        return dict(product)

    return store.update(mutate)
