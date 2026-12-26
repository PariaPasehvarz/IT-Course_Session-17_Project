#!/usr/bin/env bash
# Three purchases against the running customer-order agent.
# start_all.sh resets stock first: mouse 10, keyboard 2, monitor 0.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

purchase() {
  local title="$1"
  local json="$2"
  echo
  echo "=== $title ==="
  curl -sS -D - -o /tmp/esb-demo-body.json \
    -H 'Content-Type: application/json' \
    -X POST http://127.0.0.1:8201/purchase \
    -d "$json" | head -n 1
  .venv/bin/python -m json.tool /tmp/esb-demo-body.json
}

purchase "Buy 2 wireless mice (should confirm)" \
  '{"customer_name":"Ada","sku":"SKU-1001","quantity":2}'

purchase "Buy 5 keyboards (only 2 in stock, should reject)" \
  '{"customer_name":"Grace","sku":"SKU-1002","quantity":5}'

purchase "Buy 1 monitor (stock is 0, should reject)" \
  '{"customer_name":"Lin","sku":"SKU-1003","quantity":1}'

echo
echo "=== Stock after the demo (through Synapse) ==="
curl -sS http://127.0.0.1:8280/esb/inventory/products | .venv/bin/python -m json.tool
echo
echo "=== Orders (through Synapse) ==="
curl -sS http://127.0.0.1:8280/esb/orders | .venv/bin/python -m json.tool
