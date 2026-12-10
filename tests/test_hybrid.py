from hip.models import Passage, ScoredPassage
from hip.retrieve.hybrid import reciprocal_rank_fusion


def _p(pid: str) -> Passage:
    return Passage(
        passage_id=pid,
        document_id="doc",
        version="1",
        corpus="healthcare_guidance",
        section="s",
        section_slug="s",
        ordinal=0,
        text="t",
        title="t",
        published_date="2026-01-01",
        licence="CC0-1.0",
        status="current",
        type="guidance",
    )


def test_rrf_hand_example_ordering():
    cleaning = ScoredPassage(passage=_p("cleaning"), score=10, source="lexical")
    laptop = ScoredPassage(passage=_p("laptop"), score=5, source="lexical")
    lexical = [cleaning, laptop]
    vector = [
        ScoredPassage(passage=_p("cleaning"), score=0.9, source="vector"),
        ScoredPassage(passage=_p("other"), score=0.8, source="vector"),
        ScoredPassage(passage=_p("a"), score=0.7, source="vector"),
        ScoredPassage(passage=_p("b"), score=0.6, source="vector"),
        ScoredPassage(passage=_p("c"), score=0.5, source="vector"),
        ScoredPassage(passage=_p("d"), score=0.4, source="vector"),
        ScoredPassage(passage=_p("e"), score=0.3, source="vector"),
        ScoredPassage(passage=_p("laptop"), score=0.2, source="vector"),
    ]
    fused = reciprocal_rank_fusion([lexical, vector], k=60)
    assert fused[0].passage.passage_id == "cleaning"
    # Hand arithmetic illustration from the plan:
    cleaning_score = 1 / 61 + 1 / 61
    laptop_score = 1 / 62 + 1 / 68
    assert abs(fused[0].score - cleaning_score) < 1e-6
    laptop_fused = next(item for item in fused if item.passage.passage_id == "laptop")
    assert abs(laptop_fused.score - laptop_score) < 1e-6
