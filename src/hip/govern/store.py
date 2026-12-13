"""Append-only JSONL trace store for governed claims.

Traces live under HIP_TRACE_DIR. They do not survive an AWS task replacement.
That limit is deliberate for this teaching deploy.
"""

from __future__ import annotations

import json
import threading
from pathlib import Path

from hip.govern.models import TraceRecord


class TraceStore:
    """File-backed store: one JSON object per line, rewritten on each update."""

    def __init__(self, directory: Path) -> None:
        self.directory = directory
        self.directory.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._path = self.directory / "traces.jsonl"
        self._tool_log = self.directory / "tool_calls.jsonl"

    def save(self, record: TraceRecord) -> None:
        with self._lock:
            rows: dict[str, dict] = {}
            if self._path.exists():
                for line in self._path.read_text(encoding="utf-8").splitlines():
                    if not line.strip():
                        continue
                    payload = json.loads(line)
                    rows[payload["trace_id"]] = payload
            rows[record.trace_id] = record.model_dump()
            with self._path.open("w", encoding="utf-8") as handle:
                for payload in rows.values():
                    handle.write(json.dumps(payload, ensure_ascii=True) + "\n")

    def get(self, trace_id: str) -> TraceRecord | None:
        with self._lock:
            if not self._path.exists():
                return None
            for line in self._path.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                payload = json.loads(line)
                if payload.get("trace_id") == trace_id:
                    return TraceRecord.model_validate(payload)
            return None

    def append_tool_log(self, entry: dict) -> None:
        with self._lock:
            with self._tool_log.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(entry, ensure_ascii=True) + "\n")
