#!/usr/bin/env python3
"""Freeze terminology eval label hashes before held-out scoring."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEV = ROOT / "eval" / "terminology_dev.jsonl"
HELD = ROOT / "eval" / "terminology_heldout.jsonl"
PROJECTION = ROOT / "data" / "terminology" / "synthetic-acs-2026.12.1.json"
OUT = ROOT / "eval" / "terminology_FREEZE.json"


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    projection = json.loads(PROJECTION.read_text(encoding="utf-8")) if PROJECTION.exists() else {}
    payload = {
        "dev_hash": file_hash(DEV),
        "heldout_hash": file_hash(HELD),
        "ontology_version_iri": projection.get("release", {}).get("ontology_version_iri"),
        "projection_hash": file_hash(PROJECTION) if PROJECTION.exists() else None,
        "release_id": projection.get("release", {}).get("release_id"),
        "schema_version": projection.get("schema_version"),
    }
    OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
