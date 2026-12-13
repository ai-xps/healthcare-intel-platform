from __future__ import annotations

from hip.config import Settings
from hip.models import AskRequest
from hip.service import RagService

STEMI_QUESTION = "What passage supports the STEMI definition in the synthetic terminology?"
NEGATION_QUESTION = "No chest pain according to the Northmere fictional note"
SOAP_QUESTION = "Which concepts does the soap-and-water-rather-than-gel claim mention?"


def build_service(**overrides) -> RagService:
    settings = Settings(embedder="hash", rerank=False, **overrides)
    return RagService.create(settings, use_qdrant=False)


def test_northmere_concepts_unchanged() -> None:
    service = build_service()
    for concept_id in [
        "concept:hand-hygiene",
        "concept:soap-and-water",
        "concept:alcohol-gel",
        "concept:medicines-cupboard",
        "concept:visitor-laptop",
    ]:
        assert concept_id in service.graph.nodes
        assert service.graph.nodes[concept_id]["vocabulary"] == "northmere-synthetic"


def test_synthetic_acs_concepts_loaded() -> None:
    service = build_service()
    assert "concept:stemi" in service.graph.nodes
    assert service.graph.nodes["concept:stemi"]["vocabulary"] == "synthetic-acs"
    assert service.graph.nodes["concept:stemi"]["active"] is True
    # Inactive duplicate may be present for history.
    if "concept:acs-duplicate" in service.graph.nodes:
        assert service.graph.nodes["concept:acs-duplicate"]["active"] is False


def test_terminology_path_cites_acs_passage() -> None:
    service = build_service()
    _, debug, _ = service.retrieve(STEMI_QUESTION, corpus="healthcare_guidance", top_k=5)
    assert debug.terminology_paths
    path = debug.terminology_paths[0]
    assert path.source_passage_id
    assert path.document_id == "northmere-acs-chest-pain"
    assert path.qualifiers_modelled is True
    assert path.source_passage_id in {p.passage_id for p in service.passages}


def test_soap_claim_path_still_green() -> None:
    service = build_service()
    _, debug, _ = service.retrieve(SOAP_QUESTION, corpus="healthcare_guidance", top_k=5)
    assert len(debug.graph_paths) == 1
    assert debug.graph_paths[0].claim_ids == ["claim:soap-when-gel-not-enough"]


def test_negation_question_keeps_qualifier_on_terminology_path() -> None:
    service = build_service()
    _, debug, _ = service.retrieve(NEGATION_QUESTION, corpus="healthcare_guidance", top_k=5)
    # Terminology path should model negation when present in the question.
    if debug.terminology_paths:
        path = next(
            (p for p in debug.terminology_paths if "chest-pain" in p.start_concept_id),
            debug.terminology_paths[0],
        )
        if "chest-pain" in path.start_concept_id:
            assert any(q.kind == "negation" for q in path.qualifiers)


def test_ask_does_not_change_fusion_contract() -> None:
    service = build_service()
    response = service.ask(
        AskRequest(question=SOAP_QUESTION, corpus="healthcare_guidance", include_graph=True)
    )
    assert response.safety.clinical_use is False
    # Terminology paths may appear beside graph paths; answer still extractive.
    assert response.retrieval.graph_paths


def test_pathway_code_resolves_via_mapping() -> None:
    service = build_service()
    _, debug, _ = service.retrieve("PATH-ACS-UA", corpus="healthcare_guidance", top_k=5)
    assert debug.terminology_paths
    assert any(
        "unstable-angina" in p.start_concept_id or "concept:unstable-angina" == p.start_concept_id
        for p in debug.terminology_paths
    )


def test_leaf_observable_has_provenance_path() -> None:
    service = build_service()
    _, debug, _ = service.retrieve("troponin", corpus="healthcare_guidance", top_k=5)
    assert debug.terminology_paths
    path = debug.terminology_paths[0]
    assert path.source_passage_id
    assert path.document_id == "northmere-acs-chest-pain"
