from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path


class HashEmbedder:
    """Deterministic fake embedder for CI and unit tests. Never downloads models."""

    def __init__(self, dim: int = 32) -> None:
        self.dim = dim

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._one(text) for text in texts]

    def _one(self, text: str) -> list[float]:
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        values: list[float] = []
        while len(values) < self.dim:
            for byte in digest:
                values.append((byte / 255.0) * 2.0 - 1.0)
                if len(values) >= self.dim:
                    break
            digest = hashlib.sha256(digest).digest()
        norm = math.sqrt(sum(v * v for v in values)) or 1.0
        return [v / norm for v in values]


class BgeEmbedder:
    """Local BGE embedder. Requires models.lock.json before use in demo mode."""

    def __init__(self, model_name: str, lock_path: Path, *, require_lock: bool = True) -> None:
        self.model_name = model_name
        self.lock_path = lock_path
        self.require_lock = require_lock
        self._model = None
        self.dim = 384

    def _ensure_lock(self) -> None:
        if not self.require_lock:
            return
        if not self.lock_path.exists():
            raise RuntimeError(
                "models.lock.json is missing. Run scripts/lock_models.py after the first "
                "successful download, or set HIP_EMBEDDER=hash."
            )

    def _load(self) -> None:
        if self._model is not None:
            return
        self._ensure_lock()
        from sentence_transformers import SentenceTransformer

        self._model = SentenceTransformer(self.model_name)
        self.dim = int(self._model.get_sentence_embedding_dimension())
        self._write_lock_if_needed()

    def _write_lock_if_needed(self) -> None:
        revision = None
        try:
            revision = getattr(self._model, "model_card_data", None)
            # Best-effort: sentence-transformers stores revision on the underlying model.
            revision = getattr(getattr(self._model, "model", None), "config", None)
            revision = getattr(revision, "_name_or_path", None)
        except Exception:  # noqa: BLE001
            revision = None
        payload = {
            "embedding_model": self.model_name,
            "embedding_revision": revision or "unknown",
            "reranker_model": "cross-encoder/ms-marco-MiniLM-L-6-v2",
            "reranker_revision": "unknown",
        }
        if not self.lock_path.exists():
            self.lock_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    def embed(self, texts: list[str]) -> list[list[float]]:
        self._load()
        assert self._model is not None
        vectors = self._model.encode(texts, normalize_embeddings=True)
        return [list(map(float, row)) for row in vectors]


def build_embedder(name: str, *, model_name: str, lock_path: Path) -> HashEmbedder | BgeEmbedder:
    if name == "hash":
        return HashEmbedder()
    if name == "bge":
        return BgeEmbedder(model_name, lock_path, require_lock=True)
    raise ValueError(f"Unknown embedder: {name}")
