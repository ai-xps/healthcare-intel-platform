from __future__ import annotations

from collections import defaultdict

from hip.models import Passage, ScoredPassage


def reciprocal_rank_fusion(
    ranked_lists: list[list[ScoredPassage]],
    *,
    k: int = 60,
) -> list[ScoredPassage]:
    """Fuse rank lists with RRF. Scores are not probabilities."""
    scores: dict[str, float] = defaultdict(float)
    passages: dict[str, Passage] = {}
    for ranked in ranked_lists:
        for rank, item in enumerate(ranked, start=1):
            pid = item.passage.passage_id
            scores[pid] += 1.0 / (k + rank)
            passages[pid] = item.passage
    fused = [
        ScoredPassage(passage=passages[pid], score=score, source="rrf")
        for pid, score in scores.items()
    ]
    fused.sort(key=lambda item: item.score, reverse=True)
    return fused


def allowed_ids_for_corpus(
    passages: list[Passage],
    corpus: str,
) -> set[str] | None:
    if corpus == "all":
        return None
    return {p.document_id for p in passages if p.corpus == corpus}
