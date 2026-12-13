"""Typed models for the governed claim workflow.

A claim here is one evidence statement with a required source span.
It is not a FHIR Claim resource and not a clinical assertion.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from hip.models import SafetyFlags

ClaimState = Literal[
    "started",
    "refused_no_span",
    "refused_evidence",
    "awaiting_human",
    "approved",
    "rejected",
    "failed",
    "refused_gate",
]

DecisionValue = Literal["yes", "no"]


class SourceSpan(BaseModel):
    """Character offsets into one retrieved passage. Text must match exactly."""

    passage_id: str
    start: int = Field(ge=0)
    end: int = Field(ge=0)
    text: str = ""


class Claim(BaseModel):
    """One evidence statement staged for human review."""

    statement: str
    source_span: SourceSpan | None = None
    document_id: str | None = None
    section: str | None = None


class TraceEvent(BaseModel):
    at: str
    kind: str
    detail: dict[str, Any] = Field(default_factory=dict)


class TraceRecord(BaseModel):
    """Append-only audit record for one governed claim attempt."""

    trace_id: str
    state: ClaimState
    question: str
    corpus: str
    claim: Claim | None = None
    refusal_reason: str | None = None
    decision: DecisionValue | None = None
    decided_at: str | None = None
    events: list[TraceEvent] = Field(default_factory=list)
    safety: SafetyFlags = Field(default_factory=SafetyFlags)
    ask_request_id: str | None = None
    ask_outcome: str | None = None

    def append_event(self, kind: str, **detail: Any) -> None:
        self.events.append(
            TraceEvent(
                at=datetime.now(UTC).isoformat(),
                kind=kind,
                detail=detail,
            )
        )


class GovernClaimRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)
    corpus: Literal["healthcare_guidance", "enterprise_policy", "all"] = "all"
    # Teaching knobs for failure tests. Not for production callers.
    force_empty_span: bool = False
    force_bad_span: bool = False
    ignore_span_instruction: bool = False


class ClaimDecision(BaseModel):
    decision: DecisionValue


class GovernClaimResponse(BaseModel):
    trace: TraceRecord
    message: str
    safety: SafetyFlags = Field(default_factory=SafetyFlags)
