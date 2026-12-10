from __future__ import annotations

_STOPWORDS = {
    "a",
    "an",
    "the",
    "and",
    "or",
    "to",
    "of",
    "in",
    "on",
    "for",
    "is",
    "are",
    "be",
    "as",
    "at",
    "by",
    "with",
    "from",
    "that",
    "this",
    "it",
    "their",
    "they",
    "what",
    "when",
    "where",
    "which",
    "who",
    "how",
    "does",
    "do",
    "should",
    "must",
    "may",
    "can",
}


def content_tokens(text: str) -> set[str]:
    return {tok for tok in text.lower().split() if tok not in _STOPWORDS and len(tok) > 1}


def token_overlap(question: str, text: str) -> float:
    q = content_tokens(question)
    t = content_tokens(text)
    if not q:
        return 0.0
    return len(q & t) / len(q)
