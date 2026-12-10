from __future__ import annotations

import json
from pathlib import Path

from hip.models import Passage


def resolve_span_to_passage_ids(passages: list[Passage], document_id: str, quote: str) -> list[str]:
    quote_norm = " ".join(quote.split())
    matched: list[str] = []
    for passage in passages:
        if passage.document_id != document_id:
            continue
        text_norm = " ".join(passage.text.split())
        if quote_norm in text_norm or text_norm in quote_norm:
            matched.append(passage.passage_id)
            continue
        # Overlap by word Jaccard as fallback for packing boundaries
        q_words = set(quote_norm.lower().split())
        t_words = set(text_norm.lower().split())
        if not q_words:
            continue
        overlap = len(q_words & t_words) / len(q_words)
        if overlap >= 0.6:
            matched.append(passage.passage_id)
    return matched


def load_jsonl(path: Path) -> list[dict]:
    rows: list[dict] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        rows.append(json.loads(line))
    return rows


def resolve_labels(rows: list[dict], passages: list[Passage]) -> list[dict]:
    resolved: list[dict] = []
    for row in rows:
        relevant_ids: list[str] = []
        for span in row.get("relevant_spans", []):
            relevant_ids.extend(
                resolve_span_to_passage_ids(passages, span["document_id"], span["quote"])
            )
        item = dict(row)
        item["relevant_passage_ids"] = sorted(set(relevant_ids))
        resolved.append(item)
    return resolved
