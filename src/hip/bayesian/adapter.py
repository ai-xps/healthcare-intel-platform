from __future__ import annotations

from hip.graph.store import GraphStore
from hip.models import Passage, ScoredPassage
from hip.textutil import token_overlap


def _claim_count(path: dict) -> int:
    """GraphPath uses claim_ids. Older dicts used claims. Either list counts."""
    claim_ids = path.get("claim_ids")
    if isinstance(claim_ids, list):
        return len(claim_ids)
    claims = path.get("claims")
    if isinstance(claims, list):
        return len(claims)
    return 0


def evidence_from_retrieval(
    question: str,
    hits: list[ScoredPassage],
    store: GraphStore,
    *,
    graph_paths: list[dict] | None = None,
) -> dict[str, str]:
    """
    Map retrieval and claim-path features onto BN state labels.

    The labels are cutoffs, not probabilities. A healthcare corpus label is
    a teaching tag for fictional Northmere text, not a clinical authority.
    A count of distinct documents is only a proxy for corroboration. It does
    not test independence. A hand-verified path can mark consistency as
    aligned. That is a feature map. The path is not turned into a BN edge,
    and the retrieval score is not copied into the evidence dict.
    """
    if not hits:
        return {
            "SourceAuthority": "low",
            "TemporalApplicability": "stale",
            "ConceptMatchQuality": "poor",
            "IndependentCorroboration": "none",
            "EvidenceConsistency": "conflicted",
        }

    passage: Passage = hits[0].passage
    overlap = token_overlap(question, passage.text)

    if passage.corpus == "healthcare_guidance":
        authority = "high"
    elif passage.corpus == "enterprise_policy":
        authority = "medium"
    else:
        authority = "low"

    temporal = "current" if passage.status == "current" else "stale"

    if overlap >= 0.45:
        match = "good"
    elif overlap >= 0.2:
        match = "fair"
    else:
        match = "poor"

    distinct_docs = {h.passage.document_id for h in hits[:5]}
    if len(distinct_docs) >= 3:
        corr = "strong"
    elif len(distinct_docs) == 2:
        corr = "some"
    else:
        corr = "none"

    path_count = len(graph_paths or [])
    claim_count = sum(_claim_count(path) for path in (graph_paths or []))
    if claim_count >= 1 and path_count >= 1:
        consistency = "aligned"
    elif match == "poor":
        consistency = "conflicted"
    else:
        consistency = "mixed"

    if store.provenance_coverage() < 0.5:
        consistency = "mixed"

    return {
        "SourceAuthority": authority,
        "TemporalApplicability": temporal,
        "ConceptMatchQuality": match,
        "IndependentCorroboration": corr,
        "EvidenceConsistency": consistency,
    }
