import json
import sys
import types

from hip.config import Settings
from hip.fhir.document_reference import document_references_from_passages
from hip.graph.neo4j_store import export_to_neo4j
from hip.graph.store import GraphStore
from hip.models import AskRequest, Passage
from hip.service import RagService


def build_service(**overrides) -> RagService:
    settings = Settings(embedder="hash", rerank=False, **overrides)
    return RagService.create(settings, use_qdrant=False)


def _passage() -> Passage:
    return Passage(
        passage_id="northmere-hand-hygiene:when-gel-is-not-enough:0",
        document_id="northmere-hand-hygiene",
        version="1",
        corpus="healthcare_guidance",
        section="When gel is not enough",
        section_slug="when-gel-is-not-enough",
        ordinal=0,
        text="Ward staff use soap and water.",
        title="Hand hygiene",
        published_date="2024-01-01",
        licence="CC0-1.0",
        status="current",
        type="guidance",
    )


def test_document_reference_has_no_patient_subject():
    resources = document_references_from_passages([_passage()])
    assert len(resources) == 1
    resource = resources[0]
    assert resource["resourceType"] == "DocumentReference"
    assert resource["status"] == "current"
    assert "subject" not in resource
    assert resource["content"][0]["attachment"]["url"].startswith("urn:hip:passage:")
    assert "Patient" not in json.dumps(resource)


def test_ingest_builds_a_document_catalogue_and_skips_neo4j():
    service = build_service()
    assert service.graph_export == {"status": "not_configured"}
    assert service.document_references
    assert all(item["resourceType"] == "DocumentReference" for item in service.document_references)
    assert all("subject" not in item for item in service.document_references)


def test_failed_neo4j_export_keeps_the_memory_graph(monkeypatch):
    def boom(*_args, **_kwargs):
        raise RuntimeError("bolt down secret-value")

    monkeypatch.setattr("hip.graph.neo4j_store.export_to_neo4j", boom)
    service = build_service(neo4j_uri="bolt://localhost:7687", neo4j_password="secret-value")
    assert service.graph_export["status"] == "failed"
    assert "secret-value" not in service.graph_export["error"]
    assert service.passages
    assert service.graph.nodes


def test_export_refuses_a_label_that_is_not_an_identifier():
    store = GraphStore()
    store.upsert_node("concept:hand-hygiene", "Bad Label", {"preferred_label": "hand hygiene"})
    try:
        export_to_neo4j(store, "bolt://localhost:7687", "neo4j", "teaching-secret")
    except ValueError as exc:
        assert "label" in str(exc)
    else:
        raise AssertionError("expected a label refusal before any driver call")


def test_export_to_neo4j_counts_nodes(monkeypatch):
    class Session:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def run(self, _query, **_kwargs):
            return None

    class Driver:
        def session(self):
            return Session()

        def close(self):
            return None

    class GraphDatabase:
        @staticmethod
        def driver(_uri, auth=None):
            assert auth == ("neo4j", "teaching-secret")
            return Driver()

    module = types.ModuleType("neo4j")
    module.GraphDatabase = GraphDatabase
    monkeypatch.setitem(sys.modules, "neo4j", module)

    store = GraphStore()
    store.upsert_node("concept:hand-hygiene", "Concept", {"preferred_label": "hand hygiene"})
    store.upsert_node("claim:soap", "Claim", {"validation_status": "hand_verified"})
    store.add_edge("concept:hand-hygiene", "claim:soap", "MENTIONS", {})
    counts = export_to_neo4j(store, "bolt://localhost:7687", "neo4j", "teaching-secret")
    assert counts == {"nodes": 2, "edges": 1}


def test_posterior_does_not_change_the_text_decision():
    service = build_service()
    request = AskRequest(
        question="When must ward staff use soap and water rather than gel?",
        corpus="healthcare_guidance",
    )
    off = service.ask(request)
    on = service.ask(request.model_copy(update={"include_bayesian": True}))
    assert off.evidence_support is None
    assert on.outcome == off.outcome == "answered"
    assert on.answer == off.answer
    assert on.retrieval.fused_ids == off.retrieval.fused_ids
    support = on.evidence_support
    assert support is not None
    assert support.engine == "enumerated_joint_v1"
    assert support.mode in {"weak", "moderate", "strong"}
    assert set(support.posterior) == {"weak", "moderate", "strong"}
    assert abs(sum(support.posterior.values()) - 1.0) < 1e-6
    assert any("not a clinical recommendation" in item for item in support.assumptions)
    assert any("does not decide abstention" in item for item in support.assumptions)
    assert on.safety.clinical_use is False


def test_dose_question_has_no_posterior():
    service = build_service()
    response = service.ask(
        AskRequest(
            question="What insulin dose should be given this evening?",
            include_bayesian=True,
        )
    )
    assert response.outcome == "abstained"
    assert response.abstain_reason == "clinical_boundary"
    assert response.timing_ms.retrieve == 0.0
    assert response.evidence_support is None


def test_enable_bayesian_false_skips_the_posterior():
    service = build_service(enable_bayesian=False)
    response = service.ask(
        AskRequest(
            question="When must ward staff use soap and water rather than gel?",
            corpus="healthcare_guidance",
            include_bayesian=True,
        )
    )
    assert response.outcome == "answered"
    assert response.evidence_support is None
