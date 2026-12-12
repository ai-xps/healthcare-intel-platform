from fastapi.testclient import TestClient

import hip.api as api_module
from hip.api import create_app
from hip.config import Settings
from hip.service import RagService


def test_ask_endpoint_smoke(monkeypatch):
    monkeypatch.delenv("HIP_API_KEY", raising=False)
    settings = Settings(embedder="hash", rerank=False)

    def fake_service():
        return RagService.create(settings, use_qdrant=False)

    monkeypatch.setattr(api_module, "get_service", fake_service)
    client = TestClient(create_app())
    response = client.post(
        "/ask",
        json={
            "question": "When must ward staff use soap and water rather than gel?",
            "corpus": "healthcare_guidance",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["safety"]["clinical_use"] is False
    assert body["outcome"] in {"answered", "abstained"}
    assert body["evidence_support"] is None


def test_documents_catalogue_has_no_patient(monkeypatch):
    monkeypatch.delenv("HIP_API_KEY", raising=False)
    settings = Settings(embedder="hash", rerank=False)

    def fake_service():
        return RagService.create(settings, use_qdrant=False)

    monkeypatch.setattr(api_module, "get_service", fake_service)
    client = TestClient(create_app())
    response = client.get("/documents")
    assert response.status_code == 200
    body = response.json()
    assert body["clinical_use"] is False
    assert body["documents"]
    assert all("subject" not in item for item in body["documents"])
    assert all(item["resourceType"] == "DocumentReference" for item in body["documents"])
    assert '"resourceType":"Patient"' not in response.text.replace(" ", "")


def test_ask_requires_the_api_key_only_when_it_is_set(monkeypatch):
    monkeypatch.setenv("HIP_API_KEY", "teaching-key")
    settings = Settings(embedder="hash", rerank=False)

    def fake_service():
        return RagService.create(settings, use_qdrant=False)

    monkeypatch.setattr(api_module, "get_service", fake_service)
    client = TestClient(create_app())
    payload = {
        "question": "When must ward staff use soap and water rather than gel?",
        "corpus": "healthcare_guidance",
    }
    missing = client.post("/ask", json=payload)
    assert missing.status_code == 401
    wrong = client.post("/ask", json=payload, headers={"X-API-Key": "other"})
    assert wrong.status_code == 401
    accepted = client.post("/ask", json=payload, headers={"X-API-Key": "teaching-key"})
    assert accepted.status_code == 200
    assert accepted.json()["safety"]["clinical_use"] is False
