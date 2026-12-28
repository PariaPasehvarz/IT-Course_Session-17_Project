"""Ports and base URLs.

Every REST call that crosses a service boundary is meant to go through
Apache Synapse (ESB_BASE_URL). MCP servers and the customer-order agent
use that URL. They do not call the FastAPI processes directly.
"""

import os

INVENTORY_API_PORT = 8001
ORDER_API_PORT = 8002
SYNAPSE_PORT = 8280
INVENTORY_MCP_PORT = 8101
ORDER_MCP_PORT = 8102
INVENTORY_AGENT_PORT = 8202
CUSTOMER_AGENT_PORT = 8201

ESB_BASE_URL = os.environ.get("ESB_BASE_URL", f"http://127.0.0.1:{SYNAPSE_PORT}").rstrip("/")
INVENTORY_MCP_URL = os.environ.get(
    "INVENTORY_MCP_URL", f"http://127.0.0.1:{INVENTORY_MCP_PORT}/mcp"
)
ORDER_MCP_URL = os.environ.get("ORDER_MCP_URL", f"http://127.0.0.1:{ORDER_MCP_PORT}/mcp")

# Used only by Synapse endpoint XML and by local health checks.
INVENTORY_API_URL = f"http://127.0.0.1:{INVENTORY_API_PORT}"
ORDER_API_URL = f"http://127.0.0.1:{ORDER_API_PORT}"
INVENTORY_AGENT_URL = f"http://127.0.0.1:{INVENTORY_AGENT_PORT}"
CUSTOMER_AGENT_URL = f"http://127.0.0.1:{CUSTOMER_AGENT_PORT}"
