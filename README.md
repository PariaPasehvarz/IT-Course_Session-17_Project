# E-commerce Order Integration

Educational Service-Oriented Architecture example. A customer asks to buy a product. Two Python agents coordinate the work through two MCP servers. Apache Synapse is the enterprise service bus: REST calls between components go through it.

## How a purchase moves

```mermaid
sequenceDiagram
  participant Customer
  participant OrderAgent as Customer Order Agent
  participant ESB as Apache Synapse
  participant StockAgent as Inventory Agent
  participant StockMCP as Inventory MCP
  participant OrderMCP as Order MCP
  participant StockAPI as Inventory API
  participant OrderAPI as Order API

  Customer->>OrderAgent: POST /purchase
  OrderAgent->>ESB: POST /esb/agents/inventory/check
  ESB->>StockAgent: route
  StockAgent->>StockMCP: get_product, check_availability
  StockMCP->>ESB: GET /esb/inventory/...
  ESB->>StockAPI: route
  StockAPI-->>OrderAgent: available or not
  alt out of stock
    OrderAgent-->>Customer: REJECTED
  else in stock
    OrderAgent->>OrderMCP: create_order
    OrderMCP->>ESB: POST /esb/orders
    ESB->>OrderAPI: route
    OrderAgent->>ESB: POST /esb/agents/inventory/reserve
    ESB->>StockAgent: route
    StockAgent->>StockMCP: update_stock
    OrderAgent->>OrderMCP: update_order_status CONFIRMED
    OrderAgent->>OrderMCP: get_order
    OrderAgent-->>Customer: CONFIRMED plus trace
  end
```

The two backend services do not share a database. If stock is reserved and confirming the order then fails, the customer-order agent releases the stock and marks the order `CANCELLED`. That pair of calls is the compensating action.

## Components

| Component | Port | Role |
| --- | --- | --- |
| Inventory API | 8001 | Product details, availability, stock updates. JSON file `data/inventory.json`. |
| Order API | 8002 | Create an order, read it, change its status. JSON file `data/orders.json`. |
| Apache Synapse | 8280 | Routes `/esb/inventory`, `/esb/orders`, and `/esb/agents/inventory`. Config: `esb/synapse.xml`. |
| Inventory MCP | 8101 | Tools `get_product`, `check_availability`, `update_stock`. Calls Synapse. |
| Order MCP | 8102 | Tools `create_order`, `get_order`, `update_order_status`. Calls Synapse. |
| Inventory Agent | 8202 | Answers check, reserve, and release by calling Inventory MCP. |
| Customer Order Agent | 8201 | Runs the purchase workflow. `POST /purchase`. |

Sample catalog, restored every time you start the stack:

| SKU | Name | Price | Stock |
| --- | --- | --- | --- |
| SKU-1001 | Wireless Mouse | 25 | 10 |
| SKU-1002 | Keyboard | 45 | 2 |
| SKU-1003 | Monitor | 199 | 0 |

## What you need

- Ubuntu with Python 3.14 (the interpreter on this machine) and `curl`
- Java 8. Apache Synapse 3.0.2 was built for Java 8. This project was checked with Temurin `1.8.0_514`. A newer JDK is a poor match for this Synapse release.
- Network access the first time, so `scripts/setup_synapse.sh` can download Synapse into `runtime/`. The archive is not stored in git.

The agents run a fixed tool sequence so the demo needs no model API key. To let a model choose the same tools, start the customer-order agent with:

```bash
export LLM_BASE_URL=http://127.0.0.1:11434/v1   # any OpenAI-compatible API
export LLM_MODEL=llama3.2
export LLM_API_KEY=local                        # omit or change for a cloud key
```

`GET http://127.0.0.1:8201/health` reports `"mode": "scripted"` or `"mode": "llm"`.

## Run

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
bash scripts/start_all.sh
bash scripts/demo.sh
bash scripts/stop_all.sh
```

`start_all.sh` copies `data/seed/*.json` over `data/*.json`, so stock and orders go back to the sample each time you start.

`demo.sh` does three things:

1. Buy 2 mice. Status `CONFIRMED`, mouse stock becomes 8.
2. Buy 5 keyboards. Status `REJECTED` (only 2 are in stock). No order is created.
3. Buy 1 monitor. Status `REJECTED` (stock is 0).

Synapse writes its own log under `runtime/synapse-3.0.2/repository/logs/`. Lines with `ESB = inventory.get` (and the other route names) show the mediation. Process logs for the Python services are in `logs/`.

## Paths on the bus

Inventory, all under `http://127.0.0.1:8280`:

- `GET /esb/inventory/products/{sku}`
- `GET /esb/inventory/products/{sku}/availability/{quantity}`
- `POST /esb/inventory/products/{sku}/stock` with `{"delta": -2}` or `{"delta": 2}`

Orders:

- `POST /esb/orders` with customer name, sku, quantity, and unit price. New orders are `PENDING`.
- `GET /esb/orders/{order_id}`
- `POST /esb/orders{order_id}/status` with `{"status": "CONFIRMED"}` or `CANCELLED`

Agent calls, which the customer-order agent uses:

- `POST /esb/agents/inventory/check`
- `POST /esb/agents/inventory/reserve`
- `POST /esb/agents/inventory/release`

MCP servers listen on `/mcp` (streamable HTTP). Agents speak MCP. They do not import the FastAPI apps.

## Layout

```
agents/                 customer-order agent and inventory agent
esb/synapse.xml         mediation routes copied into Synapse on startup
mcp_servers/            inventory and order tool servers
services/               inventory and order REST APIs
shared/                 JSON file lock, ESB helper, MCP client
data/seed/              starting catalog and empty order book
scripts/                setup, start, demo, stop
runtime/                Synapse download (gitignored)
```

## Notes for the assignment

- Synapse is the only REST router. MCP tools call `http://127.0.0.1:8280`, and the customer-order agent reaches the inventory agent at `/esb/agents/inventory/*`.
- Price is a JSON number. That is fine for this demo and a poor way to store money in a real system.
- Check and reserve are two steps. The stock update itself refuses a delta that would make stock negative, so a reservation cannot oversell even if the earlier check is stale.
- Python package `mcp` 2.x renamed `FastMCP` to `MCPServer`. This project uses that 2.x API (`mcp==2.4.1`).
