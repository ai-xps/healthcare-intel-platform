#!/usr/bin/env python3
"""Download embedding/reranker models and write models.lock.json."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    from sentence_transformers import CrossEncoder, SentenceTransformer

    emb_name = "BAAI/bge-small-en-v1.5"
    rerank_name = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    emb = SentenceTransformer(emb_name)
    CrossEncoder(rerank_name)
    payload = {
        "embedding_model": emb_name,
        "embedding_revision": getattr(getattr(emb, "model", None), "name_or_path", emb_name),
        "embedding_dim": int(emb.get_sentence_embedding_dimension()),
        "reranker_model": rerank_name,
        "reranker_revision": "pinned-by-package-download",
        "qdrant_image": "qdrant/qdrant:v1.12.1",
    }
    path = ROOT / "models.lock.json"
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {path}")


if __name__ == "__main__":
    main()
