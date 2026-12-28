from hip.evaluate.citations import (
    citation_matches_span,
    quote_is_exact,
    score_citations_against_spans,
)
from hip.models import Citation


def _citation(**overrides: str) -> Citation:
    payload = {
        "passage_id": "northmere-hand-hygiene:1:alcohol-gel:0",
        "document_id": "northmere-hand-hygiene",
        "version": "1",
        "section": "Alcohol gel",
        "quote": (
            "Alcohol gel may be used when hands are not visibly soiled "
            "and soap and water is not required by the sections above."
        ),
    }
    payload.update(overrides)
    return Citation(**payload)


SPAN = {
    "document_id": "northmere-hand-hygiene",
    "quote": (
        "Alcohol gel may be used when hands are not visibly soiled "
        "and soap and water is not required by the sections above."
    ),
}


def test_matching_span_is_precise() -> None:
    citation = _citation()
    assert citation_matches_span(citation, SPAN)
    assert quote_is_exact(citation, SPAN)
    scored = score_citations_against_spans([citation], [SPAN])
    assert scored["precision"] == 1.0
    assert scored["coverage"] == 1.0
    assert scored["quote_exactness"] == 1.0


def test_wrong_document_is_not_precise() -> None:
    citation = _citation(document_id="other-document")
    scored = score_citations_against_spans([citation], [SPAN])
    assert scored["precision"] == 0.0
    assert scored["coverage"] == 0.0


def test_truncated_quote_can_match_without_exactness() -> None:
    citation = _citation(quote="Alcohol gel may be used when hands are not visibly soiled")
    scored = score_citations_against_spans([citation], [SPAN])
    assert scored["precision"] == 1.0
    assert scored["coverage"] == 1.0
    assert scored["quote_exactness"] == 0.0


def test_abstention_without_citations_has_no_precision() -> None:
    scored = score_citations_against_spans([], [SPAN])
    assert scored["precision"] is None
    assert scored["coverage"] == 0.0
