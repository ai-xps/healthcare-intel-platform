from __future__ import annotations

from hip.models import Passage, ScoredPassage


class QdrantVectorIndex:
    def __init__(self, url: str, collection: str, dim: int) -> None:
        from qdrant_client import QdrantClient
        from qdrant_client.http import models as qm

        self._qm = qm
        self.client = QdrantClient(url=url)
        self.collection = collection
        self.dim = dim
        self._ensure_collection()

    def _ensure_collection(self) -> None:
        names = {c.name for c in self.client.get_collections().collections}
        if self.collection not in names:
            self.client.create_collection(
                collection_name=self.collection,
                vectors_config=self._qm.VectorParams(
                    size=self.dim,
                    distance=self._qm.Distance.COSINE,
                ),
            )

    def upsert(self, passages: list[Passage], vectors: list[list[float]]) -> None:
        points = []
        for passage, vector in zip(passages, vectors, strict=True):
            points.append(
                self._qm.PointStruct(
                    id=abs(hash(passage.passage_id)) % (2**63 - 1),
                    vector=vector,
                    payload=passage.model_dump(),
                )
            )
        if points:
            self.client.upsert(collection_name=self.collection, points=points)

    def search(
        self,
        vector: list[float],
        *,
        limit: int,
        allowed_document_ids: set[str] | None = None,
    ) -> list[ScoredPassage]:
        query_filter = None
        if allowed_document_ids is not None:
            query_filter = self._qm.Filter(
                must=[
                    self._qm.FieldCondition(
                        key="document_id",
                        match=self._qm.MatchAny(any=list(allowed_document_ids)),
                    )
                ]
            )
        results = self.client.search(
            collection_name=self.collection,
            query_vector=vector,
            limit=limit,
            query_filter=query_filter,
        )
        scored: list[ScoredPassage] = []
        for point in results:
            passage = Passage.model_validate(point.payload)
            scored.append(
                ScoredPassage(passage=passage, score=float(point.score or 0.0), source="vector")
            )
        return scored
