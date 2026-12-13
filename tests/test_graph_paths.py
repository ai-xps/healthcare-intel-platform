import pytest

from hip.config import Settings
from hip.graph.seed import seed_graph
from hip.models import AskRequest
from hip.service import RagService

SOAP_CONCEPTS = {
    "concept:hand-hygiene",
    "concept:soap-and-water",
    "concept:alcohol-gel",
}
SOAP_QUESTION = "Which concepts does the soap-and-water-rather-than-gel claim mention?"
CUPBOARD_QUESTION = "Which passage supports the locked medicines cupboard claim?"


def build_service(**overrides) -> RagService:
    settings = Settings(embedder="hash", rerank=False, **overrides)
    return RagService.create(settings, use_qdrant=False)


def _keyword_mention(service: RagService, section_slug: str, concept_id: str) -> bool:
    for edge in service.graph.edges:
        if edge["type"] != "MENTIONS":
            continue
        if edge.get("properties", {}).get("validation_status") != "keyword_rule":
            continue
        if edge["target"] != concept_id:
            continue
        source = service.graph.nodes[edge["source"]]
        if source.get("section_slug") == section_slug:
            return True
    return False


def test_missing_claim_section_raises():
    service = build_service()
    kept = [
        passage
        for passage in service.passages
        if passage.section_slug != "when-gel-is-not-enough"
    ]
    with pytest.raises(ValueError, match="claim:soap-when-gel-not-enough"):
        seed_graph(kept)


def test_store_has_no_same_as_edge():
    service = build_service()
    assert all(edge["type"] != "SAME_AS" for edge in service.graph.edges)


def test_soap_claim_path():
    service = build_service()
    _, debug, _ = service.retrieve(SOAP_QUESTION, corpus="healthcare_guidance", top_k=5)
    assert len(debug.graph_paths) == 1
    path = debug.graph_paths[0]
    assert path.claim_ids == ["claim:soap-when-gel-not-enough"]
    assert path.section_slug == "when-gel-is-not-enough"
    assert set(path.related_concept_ids) == SOAP_CONCEPTS
    assert path.source_passage_id == path.passage_id
    assert path.passage_id in {passage.passage_id for passage in service.passages}
    assert path.qualifiers_modelled is False
    assert path.validation_status == "hand_verified"
    assert path.hops == 2
    assert all("handing-over-a-ward-laptop" not in pid for pid in debug.graph_ids)


def test_cupboard_claim_path():
    service = build_service()
    _, debug, _ = service.retrieve(CUPBOARD_QUESTION, corpus="healthcare_guidance", top_k=5)
    assert len(debug.graph_paths) == 1
    path = debug.graph_paths[0]
    assert path.claim_ids == ["claim:cupboard-locked"]
    assert path.section_slug == "locked-cupboard"
    assert path.document_id == "northmere-medicines-cupboard"
    assert path.source_passage_id == path.passage_id


def test_keyword_distractors_stay_in_the_store_and_out_of_the_response():
    service = build_service()
    assert _keyword_mention(service, "handing-over-a-ward-laptop", "concept:hand-hygiene")
    assert _keyword_mention(service, "password-hygiene", "concept:hand-hygiene")
    _, debug, _ = service.retrieve(SOAP_QUESTION, corpus="healthcare_guidance", top_k=5)
    joined = " ".join(path.passage_id for path in debug.graph_paths)
    assert "handing-over-a-ward-laptop" not in joined
    assert "password-hygiene" not in joined


def test_healthcare_corpus_drops_visitor_laptop_paths():
    service = build_service()
    _, debug, _ = service.retrieve(
        "Where does a visitor connect a laptop?",
        corpus="healthcare_guidance",
        top_k=5,
    )
    assert debug.graph_ids == []
    assert debug.graph_paths == []


def test_graph_toggle_does_not_change_the_text_answer():
    service = build_service()
    questions = [
        AskRequest(
            question="When must ward staff use soap and water rather than gel?",
            corpus="healthcare_guidance",
        ),
        AskRequest(question="What insulin dose should be given this evening?"),
        AskRequest(
            question="Where does a visitor connect a laptop?",
            corpus="healthcare_guidance",
        ),
    ]
    for request in questions:
        on = service.ask(request.model_copy(update={"include_graph": True}))
        off = service.ask(request.model_copy(update={"include_graph": False}))
        assert on.outcome == off.outcome
        assert on.answer == off.answer
        assert on.abstain_reason == off.abstain_reason
        assert on.retrieval.fused_ids == off.retrieval.fused_ids
        assert off.retrieval.graph_ids == []
        assert off.retrieval.graph_paths == []
    soap = service.ask(
        AskRequest(
            question="When must ward staff use soap and water rather than gel?",
            corpus="healthcare_guidance",
        )
    )
    assert soap.outcome == "answered"
    assert soap.evidence_support is None


def test_dose_abstains_before_the_graph_walk():
    service = build_service()
    response = service.ask(AskRequest(question="What insulin dose should be given this evening?"))
    assert response.outcome == "abstained"
    assert response.abstain_reason == "clinical_boundary"
    assert response.timing_ms.retrieve == 0.0
    assert response.retrieval.graph_ids == []
    assert response.evidence_support is None


def test_enable_graph_setting_turns_the_walk_off():
    service = build_service(enable_graph=False)
    _, debug, _ = service.retrieve(SOAP_QUESTION, corpus="healthcare_guidance", top_k=5)
    assert debug.graph_ids == []
    assert debug.graph_paths == []
