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


class GraphPath(BaseModel):
    """Ids for one hand-verified claim. Fictional provenance, not a probability."""

    start_concept_id: str
    passage_id: str
    document_id: str
    section_slug: str
    claim_ids: list[str]
    related_concept_ids: list[str]
    hops: int = Field(ge=1, le=2)
    validation_status: Literal["hand_verified"] = "hand_verified"
    qualifiers_modelled: Literal[False] = False
    source_passage_id: str


class QualifierHit(BaseModel):
    kind: Literal["negation", "temporality", "severity", "certainty", "laterality"]
    value: str


class TerminologyStep(BaseModel):
    relationship_type: str
    destination_id: str
    relationship_group: int = 0
    characteristic_type: str = "stated"
    source_passage_id: str
    validation_status: str = "hand_verified"
    release_id: str = ""


class TerminologyPath(BaseModel):
    """Synthetic terminology walk with qualifiers. Does not change fusion or the quote."""

    start_concept_id: str
    steps: list[TerminologyStep] = Field(default_factory=list)
    qualifiers: list[QualifierHit] = Field(default_factory=list)
    mapping_state: str = "accepted"
    release_id: str
    source_passage_id: str
    passage_id: str
    document_id: str
    section_slug: str
    audit_rule_id: str = "rule:terminology-path-v1"
    qualifiers_modelled: Literal[True] = True
    validation_status: Literal["hand_verified", "inferred_teaching"] = "hand_verified"


class RetrievalDebug(BaseModel):
    lexical_ids: list[str] = Field(default_factory=list)
    vector_ids: list[str] = Field(default_factory=list)
    fused_ids: list[str] = Field(default_factory=list)
    graph_ids: list[str] = Field(default_factory=list)
    reranked_ids: list[str] | None = None
    graph_paths: list[GraphPath] = Field(default_factory=list)
    terminology_paths: list[TerminologyPath] = Field(default_factory=list)
    terminology_ids: list[str] = Field(default_factory=list)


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


class EvidenceSupportResult(BaseModel):
    variable: str = "EvidenceSupport"
    posterior: dict[str, float] = Field(default_factory=dict)
    mode: str | None = None
    evidence: dict[str, str] = Field(default_factory=dict)
    engine: str | None = None
    assumptions: list[str] = Field(default_factory=list)


class RetrieveRequest(BaseModel):
    """Retrieve-only request. No generated answer is produced on this path."""

    question: str = Field(min_length=1, max_length=500)
    corpus: CorpusName = "all"
    top_k: int = Field(default=5, ge=1, le=20)
    include_graph: bool = Field(
        default=True,
        description=(
            "Return hand-verified claim paths beside text retrieval. "
            "Does not change fusion or invent citations."
        ),
    )


class RetrieveResponse(BaseModel):
    """Citation payload for downstream systems. The writer is never called."""

    request_id: str
    outcome: Literal["retrieved", "empty", "abstained"]
    abstain_reason: AbstainReason | None = None
    citations: list[Citation] = Field(default_factory=list)
    safety: SafetyFlags = Field(default_factory=SafetyFlags)
    retrieval: RetrievalDebug = Field(default_factory=RetrievalDebug)
    timing_ms: TimingMs
    generator: GeneratorInfo = Field(
        default_factory=lambda: GeneratorInfo(name="none", priced_api=False, usage="not_called")
    )


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)
    corpus: CorpusName = "all"
    top_k: int = Field(default=5, ge=1, le=20)
    include_graph: bool = Field(
        default=True,
        description=(
            "Return hand-verified claim paths beside text retrieval. "
            "Does not change the answer or the fusion score."
        ),
    )
    include_bayesian: bool = Field(
        default=False,
        description=(
            "Attach a teaching EvidenceSupport posterior beside the answer. "
            "Does not change the outcome, the quote, or the fusion score. "
            "Not a clinical recommendation."
        ),
    )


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
    evidence_support: EvidenceSupportResult | None = None
    extras: dict[str, Any] = Field(default_factory=dict)


class ScoredPassage(BaseModel):
    passage: Passage
    score: float
    source: str = "unknown"
