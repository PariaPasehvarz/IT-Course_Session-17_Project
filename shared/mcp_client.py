"""Small MCP client used by both agents.

Each call opens a streamable-HTTP session, initializes it, and invokes one
tool. That is slower than a long-lived session and much easier to follow.
"""

import json
from typing import Any

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


async def call_tool(server_url: str, name: str, arguments: dict[str, Any]) -> Any:
    async with streamable_http_client(server_url) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            result = await session.call_tool(name, arguments)

    if getattr(result, "is_error", False):
        text = " ".join(
            getattr(block, "text", str(block)) for block in getattr(result, "content", [])
        )
        raise RuntimeError(text or f"MCP tool {name} failed")

    structured = getattr(result, "structured_content", None)
    if structured is not None:
        return structured

    for block in getattr(result, "content", []):
        text = getattr(block, "text", None)
        if text:
            try:
                return json.loads(text)
            except json.JSONDecodeError:
                return {"text": text}
    return {}
