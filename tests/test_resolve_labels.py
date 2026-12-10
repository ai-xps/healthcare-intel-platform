from hip.config import ROOT, Settings
from hip.evaluate.resolve import load_jsonl, resolve_labels
from hip.service import RagService


def test_span_labels_resolve_to_passages():
    service = RagService.create(Settings(embedder="hash"), use_qdrant=False)
    rows = load_jsonl(ROOT / "eval" / "dev.jsonl")
    resolved = resolve_labels(rows, service.passages)
    answered = [r for r in resolved if r["expected_outcome"] == "answered"]
    assert answered
    assert all(r["relevant_passage_ids"] for r in answered)
