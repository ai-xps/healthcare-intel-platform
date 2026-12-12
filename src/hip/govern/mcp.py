"""Minimal MCP-shaped endpoint for one read-only tool.

Accepts only initialize, tools/list, and tools/call for read_claim_trace.
Any other tool name is denied and logged. Not a tool platform.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from hip.govern.store import TraceStore
from hip.govern.tool import TOOL_NAME, call_read_claim_trace, tool_schema


class McpRequest(BaseModel):
    jsonrpc: Literal["2.0"] = "2.0"
    id: int | str | None = None
    method: str
    params: dict[str, Any] = Field(default_factory=dict)


def handle_mcp(store: TraceStore, payload: dict[str, Any]) -> dict[str, Any]:
    """Dispatch a JSON-RPC style MCP request for the single allowed tool."""
    try:
        request = McpRequest.model_validate(payload)
    except Exception as exc:  # noqa: BLE001
        return {
            "jsonrpc": "2.0",
            "id": payload.get("id"),
            "error": {"code": -32600, "message": f"Invalid request: {exc}"},
        }

    if request.method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": request.id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {
                    "name": "hip-govern-read-only",
                    "version": "0.1.0",
                    "note": (
                        "One read-only tool for MCP familiarity. "
                        "Not a tool platform. Synthetic teaching data only."
                    ),
                },
            },
        }

    if request.method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": request.id,
            "result": {"tools": [tool_schema()]},
        }

    if request.method == "tools/call":
        name = request.params.get("name")
        arguments = request.params.get("arguments") or {}
        if name != TOOL_NAME:
            store.append_tool_log(
                {
                    "at": datetime.now(UTC).isoformat(),
                    "tool": name,
                    "trace_id": arguments.get("trace_id"),
                    "outcome": "denied",
                    "latency_ms": 0.0,
                    "reason": "tool_not_allowed",
                }
            )
            return {
                "jsonrpc": "2.0",
                "id": request.id,
                "error": {
                    "code": -32001,
                    "message": (
                        f"Tool '{name}' is not allowed. "
                        f"Only '{TOOL_NAME}' is exposed, and it is read-only."
                    ),
                },
            }
        result = call_read_claim_trace(store, arguments)
        return {
            "jsonrpc": "2.0",
            "id": request.id,
            "result": {
                "content": [{"type": "text", "text": str(result)}],
                "structuredContent": result,
                "isError": False,
            },
        }

    return {
        "jsonrpc": "2.0",
        "id": request.id,
        "error": {
            "code": -32601,
            "message": f"Method not found: {request.method}",
        },
    }
