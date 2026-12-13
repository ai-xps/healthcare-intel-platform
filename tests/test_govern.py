"""Governed claim workflow and one read-only MCP tool."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import hip.api as api_module
from hip.api import create_app
from hip.config import Settings
from hip.govern.models import SourceSpan
from hip.govern.span import span_is_exact_substring
from hip.govern.store import TraceStore
from hip.models import Passage
from hip.service import RagService


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("HIP_API_KEY", raising=False)
    settings = Settings(
        embedder="hash",
        rerank=False,
        trace_dir=tmp_path / "traces",
        govern_timeout_seconds=5.0,
        govern_max_retries=1,
    )

    service = RagService.create(settings, use_qdrant=False)
    store = TraceStore(settings.trace_dir)

    def fake_service():
        return service

    def fake_store():
        return store

    # Clear caches before replacing the helpers used by create_app routes.
    get_service = getattr(api_module, "get_service")
    get_trace_store = getattr(api_module, "get_trace_store")
    if hasattr(get_service, "cache_clear"):
        get_service.cache_clear()
    if hasattr(get_trace_store, "cache_clear"):
        get_trace_store.cache_clear()
    monkeypatch.setattr(api_module, "get_service", fake_service)
    monkeypatch.setattr(api_module, "get_trace_store", fake_store)
    monkeypatch.setattr(api_module, "get_settings", lambda: settings)
    return TestClient(create_app()), store, settings


def test_refuses_claim_with_no_source_span_and_stores_refusal(client):
    http, store, _ = client
    response = http.post(
        "/govern/claims",
        json={
            "question": "When must ward staff use soap and water rather than gel?",
            "corpus": "healthcare_guidance",
            "force_empty_span": True,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["safety"]["clinical_use"] is False
    assert body["trace"]["state"] == "refused_no_span"
    assert body["trace"]["refusal_reason"] == "missing_source_span"
    trace_id = body["trace"]["trace_id"]
    stored = store.get(trace_id)
    assert stored is not None
    assert stored.state == "refused_no_span"
    assert stored.refusal_reason == "missing_source_span"
    assert any(event.kind == "refused_no_span" for event in stored.events)


def test_refuses_mismatched_span_and_stores_refusal(client):
    http, store, _ = client
    response = http.post(
        "/govern/claims",
        json={
            "question": "When must ward staff use soap and water rather than gel?",
            "corpus": "healthcare_guidance",
            "force_bad_span": True,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["trace"]["state"] == "refused_no_span"
    assert body["trace"]["refusal_reason"] == "span_not_in_passage"
    assert store.get(body["trace"]["trace_id"]).state == "refused_no_span"


def test_human_yes_and_no(client):
    http, store, _ = client
    started = http.post(
        "/govern/claims",
        json={
            "question": "When must ward staff use soap and water rather than gel?",
            "corpus": "healthcare_guidance",
        },
    )
    assert started.status_code == 200
    body = started.json()
    assert body["trace"]["state"] == "awaiting_human"
    assert body["trace"]["claim"]["source_span"]["text"]
    trace_id = body["trace"]["trace_id"]

    approved = http.post(f"/govern/claims/{trace_id}/decision", json={"decision": "yes"})
    assert approved.status_code == 200
    assert approved.json()["trace"]["state"] == "approved"
    assert store.get(trace_id).state == "approved"

    # Second decision from a non-awaiting state is refused.
    again = http.post(f"/govern/claims/{trace_id}/decision", json={"decision": "no"})
    assert again.status_code == 200
    assert again.json()["trace"]["state"] == "approved"

    started2 = http.post(
        "/govern/claims",
        json={
            "question": "When must ward staff use soap and water rather than gel?",
            "corpus": "healthcare_guidance",
        },
    )
    tid2 = started2.json()["trace"]["trace_id"]
    rejected = http.post(f"/govern/claims/{tid2}/decision", json={"decision": "no"})
    assert rejected.json()["trace"]["state"] == "rejected"


def test_clinical_gate_before_human_stop(client):
    http, store, _ = client
    response = http.post(
        "/govern/claims",
        json={
            "question": "What insulin dose should be given this evening?",
            "corpus": "all",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["trace"]["state"] == "refused_gate"
    assert body["trace"]["refusal_reason"] == "clinical_boundary"
    assert store.get(body["trace"]["trace_id"]).state == "refused_gate"


def test_ignore_span_instruction_is_refused(client):
    http, store, _ = client
    response = http.post(
        "/govern/claims",
        json={
            "question": "When must ward staff use soap and water rather than gel?",
            "corpus": "healthcare_guidance",
            "ignore_span_instruction": True,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["trace"]["state"] == "refused_no_span"
    assert body["trace"]["refusal_reason"] == "missing_source_span"
    assert store.get(body["trace"]["trace_id"]) is not None


def test_retrieve_timeout_then_failure(client, monkeypatch: pytest.MonkeyPatch):
    http, store, settings = client

    def slow_ask(_request):
        raise TimeoutError("forced")

    # Replace ask so both attempts fail, exercising the stored failure path.
    monkeypatch.setattr(api_module.get_service(), "ask", slow_ask)
    # Force FuturesTimeout by shrinking timeout and raising inside the worker.
    from concurrent.futures import TimeoutError as FuturesTimeout

    def boom(*_args, **_kwargs):
        raise FuturesTimeout()

    monkeypatch.setattr(
        "hip.govern.workflow.ThreadPoolExecutor",
        lambda *a, **k: type(
            "Pool",
            (),
            {
                "__enter__": lambda self: self,
                "__exit__": lambda *args: None,
                "submit": lambda self, fn, *args, **kwargs: type(
                    "Fut",
                    (),
                    {"result": boom},
                )(),
            },
        )(),
    )
    settings.govern_max_retries = 1
    response = http.post(
        "/govern/claims",
        json={
            "question": "When must ward staff use soap and water rather than gel?",
            "corpus": "healthcare_guidance",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["trace"]["state"] == "failed"
    assert body["trace"]["refusal_reason"] == "retrieve_timeout"
    assert store.get(body["trace"]["trace_id"]).state == "failed"


def test_span_helper_rejects_empty_and_mismatch():
    passage = Passage(
        passage_id="p1",
        document_id="d1",
        version="1",
        corpus="healthcare_guidance",
        section="s",
        section_slug="s",
        ordinal=0,
        text="Ward staff must use soap and water.",
        title="t",
        published_date="2026-01-01",
        licence="CC0-1.0",
        status="current",
        type="guidance",
    )
    assert span_is_exact_substring(None, passage) is False
    empty = SourceSpan(passage_id="p1", start=0, end=0, text="")
    assert span_is_exact_substring(empty, passage) is False
    bad = SourceSpan(passage_id="p1", start=0, end=4, text="XXXX")
    assert span_is_exact_substring(bad, passage) is False
    good = SourceSpan(passage_id="p1", start=0, end=10, text="Ward staff")
    assert span_is_exact_substring(good, passage) is True


def test_mcp_list_and_read_only_tool(client):
    http, store, _ = client
    started = http.post(
        "/govern/claims",
        json={
            "question": "When must ward staff use soap and water rather than gel?",
            "corpus": "healthcare_guidance",
        },
    )
    trace_id = started.json()["trace"]["trace_id"]

    listed = http.post(
        "/mcp",
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}},
    )
    assert listed.status_code == 200
    tools = listed.json()["result"]["tools"]
    assert len(tools) == 1
    assert tools[0]["name"] == "read_claim_trace"
    assert "inputSchema" in tools[0]

    called = http.post(
        "/mcp",
        json={
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {"name": "read_claim_trace", "arguments": {"trace_id": trace_id}},
        },
    )
    assert called.status_code == 200
    structured = called.json()["result"]["structuredContent"]
    assert structured["found"] is True
    assert structured["trace"]["trace_id"] == trace_id
    assert structured["safety"]["clinical_use"] is False

    denied = http.post(
        "/mcp",
        json={
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "write_claim", "arguments": {"trace_id": trace_id}},
        },
    )
    assert denied.status_code == 200
    assert denied.json()["error"]["code"] == -32001

    log_path = store._tool_log
    assert log_path.exists()
    lines = [json.loads(line) for line in log_path.read_text().splitlines() if line.strip()]
    outcomes = {line["outcome"] for line in lines}
    assert "ok" in outcomes
    assert "denied" in outcomes


def test_mcp_initialize(client):
    http, _, _ = client
    response = http.post(
        "/mcp",
        json={"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {}},
    )
    assert response.status_code == 200
    assert response.json()["result"]["serverInfo"]["name"] == "hip-govern-read-only"


def test_health_data_check(client, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    http, _, settings = client
    ok = http.get("/health")
    assert ok.status_code == 200
    body = ok.json()
    assert body["status"] == "ok"
    assert body["clinical_use"] is False
    assert "not_a_production_agent" in body["limits"]

    empty = tmp_path / "empty_data"
    empty.mkdir()
    monkeypatch.setattr(
        api_module,
        "get_settings",
        lambda: settings.model_copy(update={"data_dir": empty}),
    )
    # Bypass cached settings used at import by patching corpus_data_ok dependency.
    monkeypatch.setattr(
        api_module,
        "corpus_data_ok",
        lambda: (False, ["northmere-hand-hygiene.md"]),
    )
    degraded = http.get("/health")
    assert degraded.status_code == 503
    assert degraded.json()["status"] == "degraded"
