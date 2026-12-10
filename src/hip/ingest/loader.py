from __future__ import annotations

import re
from pathlib import Path

import yaml

from hip.models import DocumentMeta

FRONT_MATTER = re.compile(r"\A---\s*\n(.*?)\n---\s*\n(.*)\Z", re.DOTALL)


def load_document(path: Path) -> tuple[DocumentMeta, str]:
    raw = path.read_text(encoding="utf-8")
    match = FRONT_MATTER.match(raw)
    if not match:
        raise ValueError(f"Document missing YAML front matter: {path}")
    meta_raw = yaml.safe_load(match.group(1)) or {}
    body = match.group(2).strip()
    meta = DocumentMeta(
        document_id=str(meta_raw["document_id"]),
        version=str(meta_raw["version"]),
        corpus=meta_raw["corpus"],
        title=str(meta_raw["title"]),
        publisher=str(meta_raw.get("publisher", "unknown")),
        published_date=str(meta_raw.get("published_date", "")),
        licence=str(meta_raw.get("licence", "unknown")),
        status=str(meta_raw.get("status", "current")),
        type=str(meta_raw.get("type", "guidance")),
        source_path=str(path),
    )
    return meta, body


def load_corpus(data_dir: Path) -> list[tuple[DocumentMeta, str]]:
    paths = sorted(data_dir.glob("*.md"))
    if not paths:
        raise FileNotFoundError(f"No markdown documents in {data_dir}")
    return [load_document(path) for path in paths]
