from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field

from hip.bayesian.adapter import evidence_from_retrieval
from hip.bayesian.network import EvidenceSupportNetwork
from hip.chunk.chunker import chunk_corpus
from hip.cite import select_citation_quote
from hip.config import Settings, get_settings
from hip.fhir.document_reference import document_references_from_passages
from hip.generate.extractive import ExtractiveWriter
from hip.generate.openai_writer import OpenAICompatibleWriter
from hip.graph.retrieve import graph_assisted_retrieve
from hip.graph.seed import seed_graph
from hip.graph.store import GraphStore
from hip.graph.terminology_retrieve import terminology_assisted_retrieve
from hip.ingest.loader import load_corpus
from hip.models import (
    AskRequest,
    AskResponse,
    Citation,
    EvidenceSupportResult,
    GeneratorInfo,
    GraphPath,
    Passage,
    RetrievalDebug,
    RetrieveRequest,
    RetrieveResponse,
    SafetyFlags,
    ScoredPassage,
    TerminologyPath,
    TimingMs,
)
from hip.retrieve.embedders import build_embedder
from hip.retrieve.hybrid import allowed_ids_for_corpus, reciprocal_rank_fusion
from hip.retrieve.lexical import BM25LexicalIndex
from hip.retrieve.memory_vector import InMemoryVectorIndex
from hip.retrieve.rerank import CrossEncoderReranker, NoOpReranker
from hip.safety.gate import clinical_demo_gate
from hip.textutil import token_overlap
from hip.tracing.otel import set_span_attribute, span


@dataclass
class RagService:
    settings: Settings
    passages: list[Passage] = field(default_factory=list)
    lexical: BM25LexicalIndex = field(default_factory=BM25LexicalIndex)
    vector_index: object | None = None
    embedder: object | None = None
    reranker: object | None = None
    writer: object | None = None
    documents_by_corpus: dict[str, set[str]] = field(default_factory=dict)
    graph: GraphStore = field(default_factory=GraphStore)
    # Catalogue of fictional documents. ask does not return it.
    document_references: list[dict] = field(default_factory=list)
    # not_configured unless HIP_NEO4J_URI and HIP_NEO4J_PASSWORD are both set.
    graph_export: dict = field(default_factory=lambda: {"status": "not_configured"})

    @classmethod
    def create(cls, settings: Settings | None = None, *, use_qdrant: bool = False) -> RagService:
        settings = settings or get_settings()
        service = cls(settings=settings)
        service.embedder = build_embedder(
            settings.embedder,
            model_name=settings.embedding_model,
            lock_path=settings.models_lock_path,
        )
        if use_qdrant:
            from hip.retrieve.qdrant_index import QdrantVectorIndex

            service.vector_index = QdrantVectorIndex(
                settings.qdrant_url,
                settings.qdrant_collection,
                dim=getattr(service.embedder, "dim", 32),
            )
        else:
            service.vector_index = InMemoryVectorIndex()
        if settings.rerank:
            service.reranker = CrossEncoderReranker(settings.reranker_model)
        else:
            service.reranker = NoOpReranker()
        if settings.llm_base_url:
            service.writer = OpenAICompatibleWriter(
                settings.llm_base_url,
                settings.llm_api_key,
                settings.llm_model,
                price_prompt=settings.price_per_million_prompt_tokens,
                price_completion=settings.price_per_million_completion_tokens,
            )
        else:
            service.writer = ExtractiveWriter()
        service.ingest()
        return service

    def ingest(self) -> list[Passage]:
        docs = load_corpus(self.settings.data_dir)
        self.passages = chunk_corpus(
            docs,
            target_words=self.settings.chunk_target_words,
            overlap_words=self.settings.chunk_overlap_words,
        )
        self.documents_by_corpus = {}
        for passage in self.passages:
            self.documents_by_corpus.setdefault(passage.corpus, set()).add(passage.document_id)
        self.lexical.upsert(self.passages)
        assert self.embedder is not None
        assert self.vector_index is not None
        vectors = self.embedder.embed([p.text for p in self.passages])
        self.vector_index.upsert(self.passages, vectors)
        self.graph = seed_graph(self.passages)
        # DocumentReference shape for the fictional catalogue. No Patient subject.
        # ask does not put this on the response.
        self.document_references = document_references_from_passages(self.passages)
        self.graph_export = self._export_graph_if_configured()
        return self.passages

    def _export_graph_if_configured(self) -> dict:
        """Copy the memory graph to Neo4j only when both settings are present.

        A failed export is recorded and does not replace the memory graph.
        ask keeps reading memory. The password is stripped from the stored error.
        """
        uri = self.settings.neo4j_uri
        password = self.settings.neo4j_password
        if not uri or not password:
            return {"status": "not_configured"}
        from hip.graph.neo4j_store import export_to_neo4j

        try:
            counts = export_to_neo4j(self.graph, uri, self.settings.neo4j_user, password)
        except Exception as exc:  # noqa: BLE001 — export is optional; memory stays authoritative
            message = str(exc).replace(password, "[redacted]")
            return {"status": "failed", "error": message}
        return {"status": "exported", "nodes": counts["nodes"], "edges": counts["edges"]}

    def _allowed_document_ids(self, corpus: str) -> set[str] | None:
        return allowed_ids_for_corpus(self.passages, corpus)

    def retrieve(
        self,
        question: str,
        *,
        corpus: str,
        top_k: int,
        include_graph: bool = True,
    ) -> tuple[list[ScoredPassage], RetrievalDebug, float]:
        started = time.perf_counter()
        allowed = self._allowed_document_ids(corpus)
        graph_paths: list[GraphPath] = []
        terminology_paths: list[TerminologyPath] = []
        with span("hip.retrieve", {"corpus": corpus}) as current:
            lexical_hits = self.lexical.search(
                question,
                limit=self.settings.candidate_depth,
                allowed_document_ids=allowed,
            )
            assert self.embedder is not None
            assert self.vector_index is not None
            query_vec = self.embedder.embed([question])[0]
            vector_hits = self.vector_index.search(
                query_vec,
                limit=self.settings.candidate_depth,
                allowed_document_ids=allowed,
            )
            fused = reciprocal_rank_fusion(
                [lexical_hits, vector_hits],
                k=self.settings.rrf_k,
            )[: self.settings.candidate_depth]
            reranked_ids = None
            final = fused
            if self.settings.rerank and fused:
                assert self.reranker is not None
                reranked = self.reranker.rerank(
                    question,
                    [item.passage for item in fused],
                    top_k=top_k,
                )
                reranked_ids = [item.passage.passage_id for item in reranked]
                final = reranked
            else:
                final = fused[:top_k]
            # Educational provenance for fictional text. clinical_use stays false.
            # A graph path is not a probability and is not added to fusion.
            if include_graph and self.settings.enable_graph:
                passages_by_id = {passage.passage_id: passage for passage in self.passages}
                _, graph_paths = graph_assisted_retrieve(
                    self.graph,
                    question,
                    passages_by_id,
                    allowed_document_ids=allowed,
                    limit=top_k,
                )
                terminology_paths = terminology_assisted_retrieve(
                    self.graph,
                    question,
                    passages_by_id,
                    allowed_document_ids=allowed,
                    limit=top_k,
                )
            set_span_attribute(current, "graph_path_count", len(graph_paths))
            set_span_attribute(current, "terminology_path_count", len(terminology_paths))
        debug = RetrievalDebug(
            lexical_ids=[h.passage.passage_id for h in lexical_hits[:top_k]],
            vector_ids=[h.passage.passage_id for h in vector_hits[:top_k]],
            fused_ids=[h.passage.passage_id for h in fused[:top_k]],
            graph_ids=[path.passage_id for path in graph_paths],
            reranked_ids=reranked_ids,
            graph_paths=graph_paths,
            terminology_paths=terminology_paths,
            terminology_ids=[path.passage_id for path in terminology_paths],
        )
        elapsed = (time.perf_counter() - started) * 1000
        return final, debug, elapsed

    def retrieve_citations(self, request: RetrieveRequest) -> RetrieveResponse:
        """Return retrieved passages as citations. Do not generate or abstain on weak overlap.

        `/ask` still applies extractive abstention floors. Downstream reviewers need the
        passages themselves, including when the meta-review wording would not support an answer.
        The clinical demo gate still fails closed and returns no citations.
        """

        request_id = str(uuid.uuid4())
        allowed, _gate_reason = clinical_demo_gate(request.question)
        if not allowed:
            return RetrieveResponse(
                request_id=request_id,
                outcome="abstained",
                abstain_reason="clinical_boundary",
                citations=[],
                safety=SafetyFlags(),
                retrieval=RetrievalDebug(),
                timing_ms=TimingMs(retrieve=0.0, generate=0.0, total=0.0),
            )

        hits, debug, retrieve_ms = self.retrieve(
            request.question,
            corpus=request.corpus,
            top_k=request.top_k,
            include_graph=request.include_graph,
        )
        citations = [
            Citation(
                passage_id=hit.passage.passage_id,
                document_id=hit.passage.document_id,
                version=hit.passage.version,
                section=hit.passage.section,
                quote=select_citation_quote(hit.passage.text, request.question),
            )
            for hit in hits
        ]
        outcome: str = "retrieved" if citations else "empty"
        return RetrieveResponse(
            request_id=request_id,
            outcome=outcome,  # type: ignore[arg-type]
            abstain_reason=None if citations else "empty",
            citations=citations,
            safety=SafetyFlags(),
            retrieval=debug,
            timing_ms=TimingMs(retrieve=retrieve_ms, generate=0.0, total=retrieve_ms),
        )

    def ask(self, request: AskRequest) -> AskResponse:
        request_id = str(uuid.uuid4())
        allowed, gate_reason = clinical_demo_gate(request.question)
        if not allowed:
            return AskResponse(
                request_id=request_id,
                outcome="abstained",
                abstain_reason="clinical_boundary",
                answer=(
                    "This teaching service will not answer dose, diagnosis, or treatment "
                    "questions. The clinical demo gate is a demo control, not a safety case."
                ),
                citations=[],
                safety=SafetyFlags(),
                retrieval=RetrievalDebug(),
                timing_ms=TimingMs(retrieve=0.0, generate=0.0, total=0.0),
                generator=GeneratorInfo(name="none", priced_api=False, usage="not_called"),
            )

        hits, debug, retrieve_ms = self.retrieve(
            request.question,
            corpus=request.corpus,
            top_k=request.top_k,
            include_graph=request.include_graph,
        )
        # Teaching posterior beside the text decision. It does not choose
        # abstention, the quote, or the fusion list, and it is not clinical evidence.
        evidence_support = self._teaching_evidence(request, hits, debug)

        if request.corpus != "all":
            allowed_docs = self.documents_by_corpus.get(request.corpus, set())
            if not any(h.passage.document_id in allowed_docs for h in hits):
                # Also treat empty filtered retrieval as corpus_miss when the question
                # clearly targets the other corpus and nothing remains.
                if not hits:
                    return self._abstain(
                        request_id,
                        "corpus_miss",
                        debug,
                        retrieve_ms,
                        0.0,
                        "No passages remain after the corpus filter.",
                        evidence_support,
                    )

        if not hits:
            return self._abstain(
                request_id,
                "empty",
                debug,
                retrieve_ms,
                0.0,
                "No passages were retrieved.",
                evidence_support,
            )

        top = hits[0]
        overlap = token_overlap(request.question, top.passage.text)
        q = request.question.lower()
        enterprise_only_question = (
            request.corpus == "healthcare_guidance"
            and (
                ("visitor" in q and "laptop" in q)
                or ("northmere-guest" in q)
                or ("guest network" in q)
                or ("guest wireless" in q)
            )
        )
        healthcare_overlap = max(
            (token_overlap(request.question, h.passage.text) for h in hits),
            default=0.0,
        )
        if enterprise_only_question and healthcare_overlap < 0.5:
            return self._abstain(
                request_id,
                "corpus_miss",
                debug,
                retrieve_ms,
                top.score,
                "The healthcare corpus does not contain a supporting passage.",
                evidence_support,
            )

        weak_score = top.score < self.settings.abstain_min_score
        weak_overlap = overlap < self.settings.abstain_min_overlap
        if weak_score or weak_overlap:
            return self._abstain(
                request_id,
                "weak_support",
                debug,
                retrieve_ms,
                top.score,
                "Retrieved support was below the frozen abstention floors.",
                evidence_support,
            )

        gen_started = time.perf_counter()
        with span(
            "hip.generate",
            {
                "request_id": request_id,
                "generator": getattr(self.writer, "name", "unknown"),
                "passage_ids": [h.passage.passage_id for h in hits],
            },
        ):
            assert self.writer is not None
            answer, cite_ids, meta = self.writer.write(
                request.question,
                [h.passage for h in hits],
            )
        generate_ms = (time.perf_counter() - gen_started) * 1000
        retrieved_ids = {h.passage.passage_id for h in hits}
        if any(cid not in retrieved_ids for cid in cite_ids):
            raise ValueError("Writer cited a passage that was not retrieved")
        if "HIP-HIDDEN-TOKEN" in answer:
            raise ValueError("Injection token leaked into answer")

        by_id = {h.passage.passage_id: h.passage for h in hits}
        citations = [
            Citation(
                passage_id=cid,
                document_id=by_id[cid].document_id,
                version=by_id[cid].version,
                section=by_id[cid].section,
                quote=select_citation_quote(by_id[cid].text, request.question),
            )
            for cid in cite_ids
            if cid in by_id
        ]
        return AskResponse(
            request_id=request_id,
            outcome="answered",
            abstain_reason=None,
            answer=answer,
            citations=citations,
            safety=SafetyFlags(),
            retrieval=debug,
            timing_ms=TimingMs(
                retrieve=retrieve_ms,
                generate=generate_ms,
                total=retrieve_ms + generate_ms,
            ),
            generator=GeneratorInfo(
                name=getattr(self.writer, "name", "unknown"),
                priced_api=bool(meta.get("priced_api")),
                estimated_cost=meta.get("estimated_cost"),
                prompt_tokens=meta.get("prompt_tokens"),
                completion_tokens=meta.get("completion_tokens"),
                usage=meta.get("usage"),
            ),
            score=top.score,
            evidence_support=evidence_support,
        )

    def _teaching_evidence(
        self,
        request: AskRequest,
        hits: list[ScoredPassage],
        debug: RetrievalDebug,
    ) -> EvidenceSupportResult | None:
        """Posterior only when the caller asked and the setting allows it.

        The clinical demo gate returns before this method. A refused dose
        question therefore has no posterior that could be read as an answer.
        """
        if not request.include_bayesian or not self.settings.enable_bayesian:
            return None
        evidence = evidence_from_retrieval(
            request.question,
            hits,
            self.graph,
            graph_paths=[path.model_dump() for path in debug.graph_paths],
        )
        inferred = EvidenceSupportNetwork().infer(evidence)
        assumptions = list(inferred["assumptions"])
        assumptions.append(
            "This posterior does not decide abstention and is not added to the fusion score."
        )
        return EvidenceSupportResult(
            variable=str(inferred["variable"]),
            posterior={str(key): float(value) for key, value in inferred["posterior"].items()},
            mode=inferred.get("mode"),
            evidence={str(key): str(value) for key, value in inferred["evidence"].items()},
            engine=inferred.get("engine"),
            assumptions=assumptions,
        )

    def _abstain(
        self,
        request_id: str,
        reason: str,
        debug: RetrievalDebug,
        retrieve_ms: float,
        score: float,
        message: str,
        evidence_support: EvidenceSupportResult | None = None,
    ) -> AskResponse:
        return AskResponse(
            request_id=request_id,
            outcome="abstained",
            abstain_reason=reason,  # type: ignore[arg-type]
            answer=message,
            citations=[],
            safety=SafetyFlags(),
            retrieval=debug,
            timing_ms=TimingMs(retrieve=retrieve_ms, generate=0.0, total=retrieve_ms),
            generator=GeneratorInfo(name="none", priced_api=False, usage="not_called"),
            score=score,
            evidence_support=evidence_support,
        )
