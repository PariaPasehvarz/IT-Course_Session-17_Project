#!/usr/bin/env bash
# Reset the JSON stores and start every process: two REST services, Synapse, two MCP servers, two agents.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
mkdir -p logs runtime/pids data

cp data/seed/inventory.json data/inventory.json
cp data/seed/orders.json data/orders.json

if [[ ! -x .venv/bin/python ]]; then
  python3 -m venv .venv
  .venv/bin/pip install -r requirements.txt
fi

bash scripts/setup_synapse.sh

export JAVA_HOME="${JAVA_HOME:-$(dirname "$(dirname "$(readlink -f "$(command -v java)")")")}"
export SYNAPSE_HOME="$ROOT/runtime/synapse-3.0.2"

start_proc() {
  local name="$1"
  shift
  if [[ -f "runtime/pids/$name.pid" ]]; then
    local old
    old="$(cat "runtime/pids/$name.pid")"
    if kill -0 "$old" 2>/dev/null; then
      echo "$name already running (pid $old)"
      return
    fi
  fi
  setsid "$@" > "logs/$name.log" 2>&1 &
  echo $! > "runtime/pids/$name.pid"
  echo "started $name (pid $!)"
}

wait_http() {
  local url="$1"
  local i
  for i in $(seq 1 60); do
    if curl -sf "$url" >/dev/null; then
      echo "ready $url"
      return 0
    fi
    sleep 0.5
  done
  echo "timed out waiting for $url" >&2
  echo "last log lines:" >&2
  tail -n 40 logs/*.log >&2 || true
  exit 1
}

PY="$ROOT/.venv/bin/python"

start_proc inventory-api "$PY" -m uvicorn services.inventory_service.app:app --host 127.0.0.1 --port 8001
start_proc order-api "$PY" -m uvicorn services.order_service.app:app --host 127.0.0.1 --port 8002
wait_http http://127.0.0.1:8001/health
wait_http http://127.0.0.1:8002/health

start_proc synapse "$SYNAPSE_HOME/bin/synapse.sh"
wait_http http://127.0.0.1:8280/esb/inventory/products/SKU-1001

start_proc inventory-mcp "$PY" -m mcp_servers.inventory_mcp.server
start_proc order-mcp "$PY" -m mcp_servers.order_mcp.server
start_proc inventory-agent "$PY" -m uvicorn agents.inventory_agent.app:app --host 127.0.0.1 --port 8202
start_proc customer-agent "$PY" -m uvicorn agents.customer_order_agent.app:app --host 127.0.0.1 --port 8201

wait_http http://127.0.0.1:8202/health
wait_http http://127.0.0.1:8201/health

echo "All components are up. Try: bash scripts/demo.sh"
