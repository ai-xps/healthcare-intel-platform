from __future__ import annotations

from hip.models import Passage, ScoredPassage


class NoOpReranker:
    def rerank(self, query: str, passages: list[Passage], *, top_k: int) -> list[ScoredPassage]:
        return [
            ScoredPassage(passage=passage, score=float(top_k - index), source="noop")
            for index, passage in enumerate(passages[:top_k])
        ]


class CrossEncoderReranker:
    def __init__(self, model_name: str) -> None:
        self.model_name = model_name
        self._model = None

    def _load(self) -> None:
        if self._model is not None:
            return
        from sentence_transformers import CrossEncoder

        self._model = CrossEncoder(self.model_name)

    def rerank(self, query: str, passages: list[Passage], *, top_k: int) -> list[ScoredPassage]:
        if not passages:
            return []
        self._load()
        assert self._model is not None
        pairs = [(query, passage.text) for passage in passages]
        scores = self._model.predict(pairs)
        ranked = sorted(
            (
                ScoredPassage(passage=passage, score=float(score), source="rerank")
                for passage, score in zip(passages, scores, strict=True)
            ),
            key=lambda item: item.score,
            reverse=True,
        )
        return ranked[:top_k]
