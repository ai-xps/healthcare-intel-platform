# ADR 0012 — Governed claim workflow beside POST /ask

## Decision

Add a bounded claim workflow on the same FastAPI service: retrieve through `RagService.ask`, extract one evidence statement, require an exact source span, stop for an explicit human yes/no, and store an append-only JSONL trace. Expose one read-only tool (`read_claim_trace`) through a minimal MCP-shaped `POST /mcp`. Deploy that same image once on AWS App Runner.

Keep the implementation in plain Python and Pydantic under `src/hip/govern/`. Do not add LangGraph or an MCP SDK for this teaching slice.

## Why

Segment 2 (Control) needs a demonstrable human stop, a stored refusal when a source span is missing, MCP familiarity without a tool platform, and one cloud health check. Graph paths and the Bayesian posterior already sit beside the text answer; the governed claim follows that pattern and does not change fusion or the extractive quote.

LangGraph remains useful reading for stateful workflows. Shipping a short state machine here keeps the lesson visible in this repository, the same way reciprocal rank fusion stayed in `src/hip/retrieve/hybrid.py`.

## Status

Accepted.

## Consequences

- Traces live under `HIP_TRACE_DIR` (default `var/traces/`). They do not survive an AWS task replacement. No database and no S3 bucket in this segment.
- Nothing is approved unless a human posts `yes`. Missing or mismatched spans become `refused_no_span` and are stored. Two non-nested citation quotes, or an empty extract, become `refused_evidence`. A trace starts as `started` and only the allowed next states are accepted. A crash before the first save leaves no trace and no approval.
- Retrieval uses the configured timeout and at most three attempts. A timed-out attempt is not joined. A later attempt may still reach `awaiting_human`. The trace is not approved on the way.
- `POST /mcp` accepts only `initialize`, `tools/list`, and `tools/call` for `read_claim_trace`. Other tool names are denied and logged.
- Domain-transfer venture records wait until this workflow and the one AWS deploy are finished.
- Fine-tuning, a second model server, Kubernetes, GCP, and CRM or market-data connections stay out of scope.
