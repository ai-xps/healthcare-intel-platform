from __future__ import annotations

import math

from hip.models import Passage, ScoredPassage


def _dot(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=True))


def _norm(a: list[float]) -> float:
    return math.sqrt(sum(x * x for x in a)) or 1.0


class InMemoryVectorIndex:
    def __init__(self) -> None:
        self._items: list[tuple[Passage, list[float]]] = []

    def upsert(self, passages: list[Passage], vectors: list[list[float]]) -> None:
        if len(passages) != len(vectors):
            raise ValueError("passages and vectors length mismatch")
        by_id = {
            passage.passage_id: (passage, vector)
            for passage, vector in zip(passages, vectors, strict=True)
        }
        kept = [item for item in self._items if item[0].passage_id not in by_id]
        kept.extend(by_id.values())
        self._items = kept

    def search(
        self,
        vector: list[float],
        *,
        limit: int,
        allowed_document_ids: set[str] | None = None,
    ) -> list[ScoredPassage]:
        scored: list[ScoredPassage] = []
        qn = _norm(vector)
        for passage, stored in self._items:
            if allowed_document_ids is not None and passage.document_id not in allowed_document_ids:
                continue
            score = _dot(vector, stored) / (qn * _norm(stored))
            scored.append(ScoredPassage(passage=passage, score=float(score), source="vector"))
        scored.sort(key=lambda item: item.score, reverse=True)
        return scored[:limit]
