from __future__ import annotations

from typing import Protocol

from hip.models import Passage, ScoredPassage


class Embedder(Protocol):
    dim: int

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Return one vector per input text."""


class VectorIndex(Protocol):
    def upsert(self, passages: list[Passage], vectors: list[list[float]]) -> None:
        """Insert or replace passage vectors."""

    def search(
        self,
        vector: list[float],
        *,
        limit: int,
        allowed_document_ids: set[str] | None = None,
    ) -> list[ScoredPassage]:
        """Return scored passages, already filtered by allowed documents."""


class LexicalIndex(Protocol):
    def upsert(self, passages: list[Passage]) -> None:
        """Build or replace the lexical index."""

    def search(
        self,
        query: str,
        *,
        limit: int,
        allowed_document_ids: set[str] | None = None,
    ) -> list[ScoredPassage]:
        """Return scored passages, already filtered by allowed documents."""


class Reranker(Protocol):
    def rerank(self, query: str, passages: list[Passage], *, top_k: int) -> list[ScoredPassage]:
        """Score query–passage pairs and return the top_k."""


class Writer(Protocol):
    name: str

    def write(
        self,
        question: str,
        passages: list[Passage],
    ) -> tuple[str, list[str], dict]:
        """
        Return answer text, citation passage ids, and generator metadata.
        Citation ids must be a subset of the retrieved passage ids.
        """
