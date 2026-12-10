from __future__ import annotations

import re

from rank_bm25 import BM25Okapi

from hip.models import Passage, ScoredPassage

TOKEN = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    return TOKEN.findall(text.lower())


class BM25LexicalIndex:
    """BM25Okapi lexical index with filter-before-score semantics."""

    def __init__(self, *, k1: float = 1.5, b: float = 0.75) -> None:
        self.k1 = k1
        self.b = b
        self._passages: list[Passage] = []
        self._tokens: list[list[str]] = []
        self._bm25: BM25Okapi | None = None

    def upsert(self, passages: list[Passage]) -> None:
        self._passages = list(passages)
        self._tokens = [tokenize(p.text) for p in self._passages]
        if self._tokens:
            self._bm25 = BM25Okapi(self._tokens, k1=self.k1, b=self.b)
        else:
            self._bm25 = None

    def search(
        self,
        query: str,
        *,
        limit: int,
        allowed_document_ids: set[str] | None = None,
    ) -> list[ScoredPassage]:
        if not self._bm25 or not self._passages:
            return []
        query_tokens = tokenize(query)
        if not query_tokens:
            return []
        scores = self._bm25.get_scores(query_tokens)
        ranked: list[ScoredPassage] = []
        for passage, score in zip(self._passages, scores, strict=True):
            if allowed_document_ids is not None and passage.document_id not in allowed_document_ids:
                continue
            if score <= 0:
                continue
            ranked.append(ScoredPassage(passage=passage, score=float(score), source="lexical"))
        ranked.sort(key=lambda item: item.score, reverse=True)
        return ranked[:limit]
