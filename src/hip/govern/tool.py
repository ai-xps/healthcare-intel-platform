"""One read-only tool: read_claim_trace.

MCP familiarity only. Typed schema, structured log, no writes, no approvals.
Not a tool platform.
"""

from __future__ import annotations

import time
from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field

from hip.govern.models import TraceRecord
from hip.govern.store import TraceStore
from hip.models import SafetyFlags


class ReadClaimTraceInput(BaseModel):
    """Typed input for the single allowed tool."""

    trace_id: str = Field(min_length=1, description="Stored governed claim trace id")


class ReadClaimTraceOutput(BaseModel):
    """Typed output. Read-only. Never mutates workflow state."""

    found: bool
    trace: TraceRecord | None = None
    message: str
    safety: SafetyFlags = Field(default_factory=SafetyFlags)


TOOL_NAME = "read_claim_trace"
TOOL_DESCRIPTION = (
    "Return one stored governed claim trace by id. Read-only. "
    "Cannot approve, reject, or write. Synthetic teaching data only."
)


def tool_schema() -> dict[str, Any]:
    """MCP tools/list payload for the single allowed tool."""
    return {
        "name": TOOL_NAME,
        "description": TOOL_DESCRIPTION,
        "inputSchema": ReadClaimTraceInput.model_json_schema(),
        "outputSchema": ReadClaimTraceOutput.model_json_schema(),
    }


def call_read_claim_trace(store: TraceStore, arguments: dict[str, Any]) -> dict[str, Any]:
    """Execute the read-only tool and append a structured log line."""
    started = time.perf_counter()
    try:
        parsed = ReadClaimTraceInput.model_validate(arguments)
    except Exception as exc:  # noqa: BLE001
        latency_ms = (time.perf_counter() - started) * 1000
        store.append_tool_log(
            {
                "at": datetime.now(UTC).isoformat(),
                "tool": TOOL_NAME,
                "trace_id": arguments.get("trace_id"),
                "outcome": "invalid_input",
                "latency_ms": round(latency_ms, 3),
                "error": type(exc).__name__,
            }
        )
        return ReadClaimTraceOutput(
            found=False,
            message=f"Invalid input: {exc}",
            safety=SafetyFlags(),
        ).model_dump()

    record = store.get(parsed.trace_id)
    latency_ms = (time.perf_counter() - started) * 1000
    if record is None:
        store.append_tool_log(
            {
                "at": datetime.now(UTC).isoformat(),
                "tool": TOOL_NAME,
                "trace_id": parsed.trace_id,
                "outcome": "not_found",
                "latency_ms": round(latency_ms, 3),
            }
        )
        return ReadClaimTraceOutput(
            found=False,
            message="No stored trace for that id.",
            safety=SafetyFlags(),
        ).model_dump()

    store.append_tool_log(
        {
            "at": datetime.now(UTC).isoformat(),
            "tool": TOOL_NAME,
            "trace_id": parsed.trace_id,
            "outcome": "ok",
            "latency_ms": round(latency_ms, 3),
            "state": record.state,
        }
    )
    return ReadClaimTraceOutput(
        found=True,
        trace=record,
        message="Trace returned. Read-only. No state change.",
        safety=SafetyFlags(),
    ).model_dump()
