from __future__ import annotations

import argparse
import hashlib
import json

from hip.config import ROOT, get_settings
from hip.evaluate.runner import run_evaluation, write_benchmark_markdown
from hip.service import RagService


def ingest_main() -> None:
    settings = get_settings()
    service = RagService.create(settings, use_qdrant=False)
    print(f"Ingested {len(service.passages)} passages from {settings.data_dir}")


def eval_main() -> None:
    report = run_evaluation()
    out = ROOT / "eval" / "last_report.json"
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    write_benchmark_markdown(report, ROOT / "docs" / "benchmarks" / "baseline.md")
    print(f"Wrote {out}")
    print("Wrote docs/benchmarks/baseline.md")


def freeze_main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--git-commit", default="unknown")
    args = parser.parse_args()
    files = ["eval/dev.jsonl", "eval/heldout.jsonl"]
    digests = {}
    for rel in files:
        data = (ROOT / rel).read_bytes()
        digests[rel] = hashlib.sha256(data).hexdigest()
    payload = {"git_commit": args.git_commit, "hashes": digests}
    path = ROOT / "eval" / "FROZEN"
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {path}")


def resolve_labels_main() -> None:
    from hip.evaluate.resolve import load_jsonl, resolve_labels

    settings = get_settings()
    service = RagService.create(settings, use_qdrant=False)
    for name in ("dev", "heldout"):
        rows = load_jsonl(ROOT / "eval" / f"{name}.jsonl")
        resolved = resolve_labels(rows, service.passages)
        out = ROOT / "eval" / f"{name}.resolved.jsonl"
        with out.open("w", encoding="utf-8") as handle:
            for row in resolved:
                handle.write(json.dumps(row) + "\n")
        print(f"Wrote {out}")
