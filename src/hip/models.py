from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

CorpusName = Literal["healthcare_guidance", "enterprise_policy", "all"]
Outcome = Literal["answered", "abstained"]
AbstainReason = Literal["clinical_boundary", "weak_support", "corpus_miss", "empty"]


class DocumentMeta(BaseModel):
    document_id: str
    version: str
    corpus: Literal["healthcare_guidance", "enterprise_policy"]
    title: str
    publisher: str
    published_date: str
    licence: str
    status: str = "current"
    type: str = "guidance"
    source_path: str | None = None


class Passage(BaseModel):
    passage_id: str
    document_id: str
    version: str
    corpus: Literal["healthcare_guidance", "enterprise_policy"]
    section: str
    section_slug: str
    ordinal: int
    text: str
    title: str
    published_date: str
    licence: str
    status: str
    type: str


class Citation(BaseModel):
    passage_id: str
    document_id: str
    version: str
    section: str
    quote: str


class SafetyFlags(BaseModel):
    clinical_use: bool = False
    validation: Literal["not_clinically_validated"] = "not_clinically_validated"
    policy_gate: Literal["demo_control_not_a_safety_case"] = "demo_control_not_a_safety_case"


class RetrievalDebug(BaseModel):
    lexical_ids: list[str] = Field(default_factory=list)
    vector_ids: list[str] = Field(default_factory=list)
    fused_ids: list[str] = Field(default_factory=list)
    reranked_ids: list[str] | None = None


class TimingMs(BaseModel):
    retrieve: float
    generate: float
    total: float


class GeneratorInfo(BaseModel):
    name: str
    priced_api: bool
    estimated_cost: float | None = None
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    usage: str | None = None


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)
    corpus: CorpusName = "all"
    top_k: int = Field(default=5, ge=1, le=20)


class AskResponse(BaseModel):
    request_id: str
    outcome: Outcome
    abstain_reason: AbstainReason | None = None
    answer: str
    citations: list[Citation] = Field(default_factory=list)
    safety: SafetyFlags = Field(default_factory=SafetyFlags)
    retrieval: RetrievalDebug = Field(default_factory=RetrievalDebug)
    timing_ms: TimingMs
    generator: GeneratorInfo
    score: float | None = None
    extras: dict[str, Any] = Field(default_factory=dict)


class ScoredPassage(BaseModel):
    passage: Passage
    score: float
    source: str = "unknown"
