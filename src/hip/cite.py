"""Select a query-relevant citation sentence from a retrieved passage.

The selector uses only the question and the passage text. It does not read
held-out labels. Independent human citation labels remain a separate gap.
"""

from __future__ import annotations

import re

from hip.textutil import token_overlap

_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")


def split_sentences(text: str) -> list[str]:
    """Split passage text into sentences after collapsing whitespace."""

    cleaned = " ".join(text.split())
    if not cleaned:
        return []
    parts = [part.strip() for part in _SENTENCE_SPLIT.split(cleaned) if part.strip()]
    return parts or [cleaned]


def select_citation_quote(passage_text: str, question: str, *, limit: int = 280) -> str:
    """Return the sentence that overlaps the question most, then truncate."""

    sentences = split_sentences(passage_text)
    if not sentences:
        return ""
    ranked = sorted(
        enumerate(sentences),
        key=lambda item: (token_overlap(question, item[1]), -item[0]),
        reverse=True,
    )
    chosen = ranked[0][1]
    if len(chosen) <= limit:
        return chosen
    return chosen[:limit]
