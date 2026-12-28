"""Score emitted citations against held-out source-span labels.

These scores use the author-written held-out quotes. They are not independent
human labels and they are not a clinical citation audit.
"""

from __future__ import annotations

from typing import Any, Protocol


class CitedPassage(Protocol):
    document_id: str
    quote: str


def normalise_text(value: str) -> str:
    """Collapse case and whitespace so quote comparison is stable."""

    return " ".join(value.lower().split())


def citation_matches_span(citation: CitedPassage, span: dict[str, Any]) -> bool:
    """Return True when a citation covers one labelled source span."""

    quote = normalise_text(citation.quote)
    labelled = normalise_text(str(span.get("quote") or ""))
    if not quote or not labelled:
        return False
    document_id = span.get("document_id")
    if document_id and citation.document_id != document_id:
        return False
    return quote in labelled or labelled in quote


def quote_is_exact(citation: CitedPassage, span: dict[str, Any]) -> bool:
    """Return True when the citation quote equals the labelled span after normalisation."""

    if span.get("document_id") and citation.document_id != span.get("document_id"):
        return False
    return normalise_text(citation.quote) == normalise_text(str(span.get("quote") or ""))


def score_citations_against_spans(
    citations: list[CitedPassage],
    spans: list[dict[str, Any]],
) -> dict[str, float | int | None]:
    """Compute source-span precision, coverage, and quote exactness for one answer."""

    labelled = [span for span in spans if str(span.get("quote") or "").strip()]
    precise = 0
    exact = 0
    for citation in citations:
        matched = next((span for span in labelled if citation_matches_span(citation, span)), None)
        if matched is not None:
            precise += 1
            if quote_is_exact(citation, matched):
                exact += 1
    covered = 0
    for span in labelled:
        if any(citation_matches_span(citation, span) for citation in citations):
            covered += 1
    return {
        "citation_count": len(citations),
        "labelled_span_count": len(labelled),
        "precise_citations": precise,
        "exact_quotes": exact,
        "covered_spans": covered,
        "precision": (precise / len(citations)) if citations else None,
        "coverage": (covered / len(labelled)) if labelled else None,
        "quote_exactness": (exact / len(citations)) if citations else None,
    }
