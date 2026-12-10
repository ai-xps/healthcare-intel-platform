from fastapi.testclient import TestClient

import hip.api as api_module
from hip.api import create_app
from hip.config import Settings
from hip.service import RagService


def test_ask_endpoint_smoke(monkeypatch):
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
