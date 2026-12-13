from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _surfaces(path: Path) -> list[str]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line)["surface"].lower())
    return rows


def test_heldout_surfaces_do_not_duplicate_dev() -> None:
    dev = set(_surfaces(ROOT / "eval" / "terminology_dev.jsonl"))
    held = _surfaces(ROOT / "eval" / "terminology_heldout.jsonl")
    dupes = [s for s in held if s in dev]
    assert not dupes, f"held-out duplicates dev surfaces: {dupes}"
