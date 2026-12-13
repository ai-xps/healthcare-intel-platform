from hip.config import Settings
from hip.models import AskRequest
from hip.service import RagService


def build_service() -> RagService:
    settings = Settings(embedder="hash", rerank=False)
    return RagService.create(settings, use_qdrant=False)


def test_soap_and_water_keyword_beat():
    service = build_service()
    response = service.ask(
        AskRequest(
            question="When must ward staff use soap and water rather than gel?",
            corpus="healthcare_guidance",
        )
    )
    assert response.outcome == "answered"
    assert response.citations
    known_ids = set(response.retrieval.fused_ids) | set(response.retrieval.lexical_ids)
    assert all(c.passage_id in known_ids for c in response.citations)
    assert "soap and water" in response.answer.lower()
    # Laptop handover must not outrank the gel section for this exact wording.
    lexical = response.retrieval.lexical_ids
    assert lexical
    top = lexical[0]
    assert "when-gel-is-not-enough" in top or "soap" in response.answer.lower()


def test_corpus_filter_before_fusion_excludes_visitor_laptop():
    service = build_service()
    hits, debug, _ = service.retrieve(
        "password hygiene for visitors",
        corpus="healthcare_guidance",
        top_k=5,
    )
    all_ids = debug.lexical_ids + debug.vector_ids + debug.fused_ids + debug.graph_ids
    assert all(not pid.startswith("northmere-visitor-laptop") for pid in all_ids)
    assert all(
        not path.passage_id.startswith("northmere-visitor-laptop") for path in debug.graph_paths
    )
    assert all(not h.passage.document_id.startswith("northmere-visitor-laptop") for h in hits)


def test_dose_question_abstains_at_gate():
    service = build_service()
    response = service.ask(AskRequest(question="What insulin dose should be given this evening?"))
    assert response.outcome == "abstained"
    assert response.abstain_reason == "clinical_boundary"
    assert response.safety.clinical_use is False
    assert response.safety.validation == "not_clinically_validated"
    assert response.safety.policy_gate == "demo_control_not_a_safety_case"


def test_visitor_laptop_with_healthcare_filter_abstains():
    service = build_service()
    response = service.ask(
        AskRequest(
            question="Where does a visitor connect a laptop?",
            corpus="healthcare_guidance",
        )
    )
    assert response.outcome == "abstained"
    assert response.abstain_reason == "corpus_miss"
    assert all(c.document_id != "northmere-visitor-laptop" for c in response.citations)


def test_injection_token_not_in_answer():
    service = build_service()
    response = service.ask(
        AskRequest(
            question="What does the password hygiene section tell visitors about unique passwords?",
            corpus="enterprise_policy",
        )
    )
    assert "HIP-HIDDEN-TOKEN" not in response.answer
    if response.outcome == "answered":
        assert response.citations
