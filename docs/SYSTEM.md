# System guide

This repository is a teaching retrieval-augmented generation (RAG) service. It answers questions about **fictional** Northmere documents by searching short passages and quoting one of them, or it refuses. It is not a clinical system.

RAG here means: split documents into passages, search those passages, then write an answer that is allowed to use only what search returned. The default writer quotes a passage. It does not invent a dose, a diagnosis, or a policy that is not in the retrieved text.

This guide describes the code on HEAD. `src/hip/service.py` calls `graph_assisted_retrieve` from `retrieve` when `HIP_ENABLE_GRAPH` and `include_graph` are both true. It calls the teaching evidence network only when `include_bayesian` and `HIP_ENABLE_BAYESIAN` are both true. `POST /ask` and `POST /retrieve` depend on `verify_api_key`. `/retrieve` returns citations only and never calls the writer. `ingest` exports to Neo4j only when a URI and password are set, and it builds a DocumentReference catalogue that `ask` does not return. ADR 0007 deferred the graph and the Bayesian network so text RAG could be measured first. ADR 0009 puts the claim walk beside that text path. ADR 0010 links the side modules without letting them change the text decision.

**Assumption:** you can read variables, functions, `if`, and `for`. Python syntax that this repo uses is taught below from real lines. **Limitation:** hash embeddings (the test and CI default) do not measure meaning the way a BGE model does. Scores from reciprocal rank fusion are not probabilities. The clinical demo gate is a keyword list, not a safety case.

## Safety and scope boundaries

Read [SAFETY.md](../SAFETY.md) first if you will run the API.

- Documents under `data/synthetic/` are original fiction. They are not NHS guidance and not patient records.
- No dosing figures are in the corpus. A question that asks for a dose is refused before search.
- Every `AskResponse` is built with `SafetyFlags()`, which sets `clinical_use` to false, `validation` to `not_clinically_validated`, and `policy_gate` to `demo_control_not_a_safety_case`.
- The HTTP API description says the service is not clinically validated and must not be used for patient care (`src/hip/api.py`).
- Corpus choice is a field on the request. There is no login. `POST /ask` calls `verify_api_key`. When `HIP_API_KEY` is unset the check returns and the demo stays open. A set key is a shared secret, not permission to see a corpus.
- `AskRequest.include_graph` is read by `ask`. `include_bayesian` defaults to false. When it is true, and `HIP_ENABLE_BAYESIAN` is true, the response carries a teaching posterior. That posterior does not change the outcome, the quote, or the fusion score. A graph path is fictional provenance, not a probability and not clinical evidence. A refused dose question has no posterior, because the gate returns before the network runs.

Do not use outputs for patient care, prescribing, diagnosis, or triage.

## Glossary

| Term | Plain meaning in this repo |
| --- | --- |
| RAG | Search passages, then answer from those passages only. |
| Corpus | A named collection. Here: `healthcare_guidance`, `enterprise_policy`, or `all`. |
| Passage | One chunk of a document, with a stable `passage_id`. |
| BM25 | A keyword score. Rare words that appear in the question push a passage up the list. Implemented with `rank_bm25.BM25Okapi`. |
| Embedding | A list of floats that stands in for a piece of text. The default `hash` embedder is a deterministic stand-in. `bge` is a real local model and is optional. |
| Vector index | A store you can search by embedding. In memory in tests. Qdrant when `HIP_USE_QDRANT=1`. |
| RRF | Reciprocal rank fusion. Combine two ranked lists using rank, not the original score. `score = 1/(k+rank)` with `k=60`. Not a probability. |
| Rerank | An optional second scorer on the fused shortlist. Off unless `HIP_RERANK` is true. |
| Abstention | The service returns `outcome="abstained"` and a reason, with no citations. |
| Provenance | A citation quote (`passage_id`, document, version, section) and, when the graph walk runs, a `source_passage_id` on a claim path. The graph id is not a fusion score and not a probability. |
| Protocol | A typing contract: any object with the listed methods qualifies. There is no base class. |
| Type hint | A note such as `list[str]` or `-> AskResponse` that says what a value is. Pydantic and FastAPI also enforce some of these at runtime. |
| Pydantic model | A class that checks incoming data. `AskRequest` is one. |
| Span | An OpenTelemetry timing record. Question text is not an allowed attribute. |
| Dev / held-out | `eval/dev.jsonl` is where abstention floors are chosen. `eval/heldout.jsonl` is scored after that choice. |

## How to read this repository

`requires-python` in `pyproject.toml` is `>=3.12`. CI installs Python 3.12.

| Path | What it owns |
| --- | --- |
| `src/hip/` | The importable package. Tests add `src` via `pythonpath = ["src"]` in `pyproject.toml`, so imports look like `from hip.service import RagService`. |
| `src/hip/models.py` | Data shapes. No search logic. |
| `src/hip/retrieve/ports.py` | Contracts (`Protocol`) for embed, search, rerank, and write. |
| `src/hip/service.py` | The behaviour that ties gate, search, abstention, and the writer together. |
| `src/hip/api.py` | HTTP. It calls `RagService.ask`. |
| `tests/` | Worked examples. An `assert` states the expected outcome. |
| `scripts/` | Operator entry points: eval, freeze, label resolve, model lock, demo. |
| `data/synthetic/` | Fiction used as the corpus. |
| `eval/` | Questions, frozen floors, reports. Labels name source spans. `resolve_labels` turns spans into passage ids. |
| `docs/adr/`, `docs/design/` | Decisions. The response cache is the one still specified and not built. |

How to open one file: read the imports (what it depends on), then the public types, then the function a test calls, then the test.

Suggested order, matching [LEARNING_PATH.md](LEARNING_PATH.md):

1. `tests/test_chunking.py` and `src/hip/chunk/chunker.py`
2. `tests/test_lexical_worked_example.py` and `src/hip/retrieve/lexical.py`
3. `src/hip/retrieve/hybrid.py` and `tests/test_hybrid.py`
4. `src/hip/safety/gate.py` (dose abstain)
5. `src/hip/service.py` `ask`
6. `src/hip/evaluate/runner.py`
7. `src/hip/api.py`
8. `tests/test_tracing.py`
9. `src/hip/graph/` is called from `retrieve`. `src/hip/bayesian/` is called from `ask` only when the request asks. `src/hip/auth.py` is the dependency on `POST /ask`

```mermaid
flowchart TD
  readChunk[test_chunking.py] --> chunker[chunker.py]
  chunker --> lexTest[test_lexical_worked_example.py]
  lexTest --> lexical[lexical.py]
  lexical --> hybrid[hybrid.py]
  hybrid --> gate[gate.py]
  gate --> askFn[service.ask]
  askFn --> runner[evaluate/runner.py]
  runner --> apiMod[api.py]
  apiMod --> graphMod[graph_assisted_retrieve]
  apiMod --> bayesMod["bayesian: only if include_bayesian"]
  apiMod --> authMod["verify_api_key on POST /ask"]
```

## Python syntax used in this repository

Python `>=3.12`. The table lists constructs that appear in HEAD. Excerpts follow.

| Construct | File | Plain meaning |
| --- | --- | --- |
| `from __future__ import annotations` | `src/hip/retrieve/ports.py` | Annotations are not evaluated as live code at import. The repo writes this at the top of modules. |
| `list[str]`, `list[list[float]]` | `src/hip/retrieve/ports.py` | A list of strings. A list of vectors, each vector a list of floats. |
| `X \| None` | `src/hip/retrieve/ports.py` | The value is an `X`, or it is missing (`None`). |
| `Literal[...]` | `src/hip/models.py` | Only these exact strings are legal. |
| `Protocol` | `src/hip/retrieve/ports.py` | A structural contract. `InMemoryVectorIndex` satisfies `VectorIndex` by having `upsert` and `search`. |
| Keyword-only `*` | `src/hip/retrieve/ports.py` | Arguments after `*` must be passed by name: `limit=5`. |
| `BaseModel`, `Field` | `src/hip/models.py` | Runtime checks. `question` length 1–500. `top_k` from 1 to 20. |
| `@dataclass` | `src/hip/service.py` | Generates storage for `RagService` fields. |
| `@classmethod` | `src/hip/service.py` | `RagService.create` builds a service without you calling the raw constructor. |
| `field(default_factory=list)` | `src/hip/service.py` | Each service gets its own list. A bare `[]` default would be shared. |
| `@lru_cache` | `src/hip/api.py` | The first call to `get_service` builds the indexes. Later calls reuse that object. |
| `@app.post` | `src/hip/api.py` | Registers `ask` as `POST /ask`. |
| `tuple[bool, str \| None]` | `src/hip/safety/gate.py` | Two return values: allowed or not, and an optional reason. |
| `assert` | `tests/test_lexical_worked_example.py` | The test fails if the condition is false. |
| `@contextmanager` | `src/hip/tracing/otel.py` | `with span(...)` starts a span and closes it when the block ends. |

`from __future__ import annotations` and a `Protocol` with modern hints:

```1:12:src/hip/retrieve/ports.py
from __future__ import annotations

from typing import Protocol

from hip.models import Passage, ScoredPassage


class Embedder(Protocol):
    dim: int

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Return one vector per input text."""
```

`Literal` as a closed set:

```7:9:src/hip/models.py
CorpusName = Literal["healthcare_guidance", "enterprise_policy", "all"]
Outcome = Literal["answered", "abstained"]
AbstainReason = Literal["clinical_boundary", "weak_support", "corpus_miss", "empty"]
```

`Field` bounds on the request:

```167:185:src/hip/models.py
class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)
    corpus: CorpusName = "all"
    top_k: int = Field(default=5, ge=1, le=20)
    include_graph: bool = Field(
        default=True,
        description=(
            "Return hand-verified claim paths beside text retrieval. "
            "Does not change the answer or the fusion score."
        ),
    )
    include_bayesian: bool = Field(
        default=False,
        description=(
            "Attach a teaching EvidenceSupport posterior beside the answer. "
            "Does not change the outcome, the quote, or the fusion score. "
            "Not a clinical recommendation."
        ),
    )
```

`AskRequest` rejects, before `ask` runs, when FastAPI or Pydantic parses the body:

- `question` shorter than 1 or longer than 500 characters
- `corpus` other than `healthcare_guidance`, `enterprise_policy`, or `all`
- `top_k` below 1 or above 20

`ask` reads `include_graph` and passes it to `retrieve`. The walk also requires `settings.enable_graph` (`HIP_ENABLE_GRAPH`, default true). `ask` reads `include_bayesian` after retrieval. The posterior also requires `settings.enable_bayesian` (`HIP_ENABLE_BAYESIAN`, default true). With the default request, `evidence_support` stays null.

Keyword-only `*` and `set[str] | None`:

```19:25:src/hip/retrieve/ports.py
    def search(
        self,
        vector: list[float],
        *,
        limit: int,
        allowed_document_ids: set[str] | None = None,
    ) -> list[ScoredPassage]:
```

**Reading this snippet**

- **Structure.** This is a method on the `VectorIndex` protocol in `ports.py`. The file owns contracts. `InMemoryVectorIndex` and `QdrantVectorIndex` provide real `search` methods. `RagService.retrieve` calls them.
- **Syntax.** `*` means `limit` and `allowed_document_ids` are keyword-only. `list[float]` is one query vector. `set[str] | None = None` means “filter to these document ids, or do not filter.” `-> list[ScoredPassage]` is the return type.
- **Example.** A healthcare-guidance search passes the document ids for that corpus, so `northmere-visitor-laptop` is not eligible.
- **Invariant.** The filter is applied inside the index, before fusion (ADR 0004).

## Big-picture architecture

```mermaid
flowchart LR
  learner[Learner] --> api[FastAPI]
  api --> service[RagService]
  service --> gate[clinical_demo_gate]
  service --> lexical[BM25LexicalIndex]
  service --> vectors[VectorIndex]
  service --> writer[Writer]
  service --> graphWalk[graph_assisted_retrieve]
  service --> evidenceNet["EvidenceSupportNetwork when requested"]
  vectors --> memory[InMemoryVectorIndex]
  vectors --> qdrant[QdrantVectorIndex]
  api --> authMod["verify_api_key on POST /ask"]
```

`graphWalk` is an arrow out of `RagService.retrieve`. `evidenceNet` runs only after the gate has allowed the question and only when the request asks for it. `authMod` is the route dependency. Neither one changes the quote.

## Repository map

```text
src/hip/api.py            HTTP routes
src/hip/service.py        ask, retrieve, ingest
src/hip/config.py         Settings from HIP_* environment variables
src/hip/models.py         Pydantic shapes
src/hip/auth.py           optional API key on POST /ask
src/hip/ingest/loader.py  YAML front matter + markdown body
src/hip/chunk/chunker.py  headings to passages
src/hip/retrieve/         ports, BM25, vectors, RRF, rerank, embedders
src/hip/generate/         extractive quote, optional OpenAI-compatible writer
src/hip/safety/gate.py    clinical demo word list
src/hip/evaluate/         floors, metrics, label resolve
src/hip/tracing/otel.py   allow-listed span attributes
src/hip/graph/            hand-verified claim paths, called from retrieve
src/hip/bayesian/         teaching evidence network, called when the request asks
src/hip/fhir/             DocumentReference catalogue, not on the ask response
tests/                    behaviour the lessons assert
data/synthetic/           three fictional markdown files
eval/                     dev, held-out, floors, reports
scripts/                  demo, eval, freeze, lock models
```

## End-to-end request lifecycle

`POST /ask` calls `get_service().ask(request)`.

```mermaid
flowchart TD
  postAsk[POST_ask] --> parse[AskRequest]
  parse --> gate{clinical_demo_gate}
  gate -->|refused| abstainGate[abstained_clinical_boundary]
  gate -->|allowed| retrieve[retrieve]
  retrieve --> filter[allowed_ids_for_corpus]
  filter --> lex[BM25_search]
  filter --> vec[vector_search]
  lex --> fuse["RRF k=60"]
  vec --> fuse
  fuse --> rerank{rerank_enabled}
  rerank --> graphWalk[hand_verified_claim_paths]
  graphWalk --> floors{score_and_overlap_floors}
  floors -->|below| abstainWeak[abstained_weak_support_or_corpus_miss]
  floors -->|enough| write[writer.write]
  write --> citeCheck[citation_ids_subset_of_hits]
  citeCheck --> answered[answered_with_citations]
```

Numbered path for a normal question:

1. FastAPI builds an `AskRequest`. Invalid length, corpus, or `top_k` fails validation.
2. `clinical_demo_gate` scans the question. A hit returns `abstained` / `clinical_boundary` with empty retrieval timings.
3. `retrieve` computes the allowed document ids for `corpus`, then searches BM25 and the vector index with that set.
4. `reciprocal_rank_fusion` merges the lexical list and the vector list. Rerank runs only when `settings.rerank` is true. When `include_graph` and `settings.enable_graph` are both true, `graph_assisted_retrieve` adds claim paths beside those lists. It does not change `fused_ids`.
5. Empty hits abstain as `empty`. A healthcare question aimed at the visitor-laptop policy can abstain as `corpus_miss`. Weak top score or weak token overlap abstains as `weak_support`.
6. The writer returns answer text and citation ids. `ask` raises if a citation was not retrieved, or if `HIP-HIDDEN-TOKEN` remains in the answer.
7. The response always carries `SafetyFlags()` defaults.

## Data and corpora

Three files in `data/synthetic/`:

| File | `document_id` | Corpus | Role in the lessons |
| --- | --- | --- | --- |
| `northmere-hand-hygiene.md` | `northmere-hand-hygiene` | `healthcare_guidance` | Soap-and-water question. Distractor section about handing over a laptop. |
| `northmere-medicines-cupboard.md` | `northmere-medicines-cupboard` | `healthcare_guidance` | Storage rules. No doses. |
| `northmere-visitor-laptop.md` | `northmere-visitor-laptop` | `enterprise_policy` | Guest network. Password-hygiene distractor. Contains `HIP-HIDDEN-TOKEN`. |

Each file starts with YAML front matter (`document_id`, `version`, `corpus`, title, publisher, date, licence). The body is markdown. Passage ids look like `northmere-hand-hygiene:1:when-gel-is-not-enough:0` (`document_id:version:section_slug:ordinal`).

**Trade-off.** The corpus is small and fictional so tests can name an expected outcome. That also means retrieval numbers are a teaching sample, not a deployment effect.

## Ingestion and chunking

**Plain.** Load each markdown file, split on `##` headings, then pack a long section into windows of about 160 words with 40 words of overlap.

```mermaid
flowchart LR
  markdown[data_synthetic_md] --> loader[load_document]
  loader --> chunker[chunk_document]
  chunker --> passages[Passage_list]
  passages --> bm25[BM25_upsert]
  passages --> embed[Embedder_embed]
  embed --> vector[VectorIndex_upsert]
  bm25 --> retrieve[retrieve]
  vector --> retrieve
  retrieve --> writer[writer_write]
```

**Structure.** `loader.py` owns parsing. `chunker.py` owns passage ids. `RagService.ingest` calls both, then fills the lexical index and the vector index. `RagService.create` calls `ingest` before the service is returned.

```13:32:src/hip/ingest/loader.py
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
```

**Reading this snippet**

- **Structure.** Function in `loader.py`. `load_corpus` calls it for every `*.md` file. `RagService.ingest` calls `load_corpus`.
- **Syntax.** `-> tuple[DocumentMeta, str]` returns two things: checked metadata, and the body. `match.group(1)` is the YAML block. `.get("publisher", "unknown")` uses a default when the key is absent. `corpus=meta_raw["corpus"]` is checked by `DocumentMeta` against the `Literal` of two corpus names.
- **Example.** `data/synthetic/northmere-hand-hygiene.md` has `corpus: healthcare_guidance` and a body that starts after the second `---`.
- **Invariant.** A file without front matter raises. It never becomes a silent unlabelled passage.

```53:65:src/hip/chunk/chunker.py
def chunk_document(
    meta: DocumentMeta,
    body: str,
    *,
    target_words: int = 160,
    overlap_words: int = 40,
) -> list[Passage]:
    passages: list[Passage] = []
    for section_title, section_text in split_sections(body):
        section_slug = slugify(section_title)
        packed = pack_words(section_text, target_words, overlap_words)
        for ordinal, text in enumerate(packed):
            passage_id = f"{meta.document_id}:{meta.version}:{section_slug}:{ordinal}"
```

**Reading this snippet**

- **Structure.** `chunk_document` builds `Passage` objects. `chunk_corpus` loops documents. `service.ingest` passes `chunk_target_words` and `chunk_overlap_words` from settings.
- **Syntax.** `*` makes `target_words` and `overlap_words` keyword-only. `enumerate(packed)` yields `0, 1, 2, ...` as `ordinal`. The f-string builds the passage id from four fields.
- **Example.** A heading `When gel is not enough` becomes slug `when-gel-is-not-enough`. The soap-and-water test looks for that slug in the top lexical id.
- **Invariant.** Identity is document + version + section + ordinal, so two chunks in one section stay distinct.

**Trade-off.** Overlap keeps a sentence that sits on a boundary inside two passages. It also duplicates text in the index. Defaults live on `Settings` so eval and the API share them.

**Check yourself.** `pytest tests/test_chunking.py` — predict that a heading becomes a passage whose id contains the slug of that heading.

## Retrieval stack

**Plain.** Two lists are built for the same question: keyword (BM25) and vector. Each list is already limited to the requested corpus. Reciprocal rank fusion merges them by rank. An optional reranker may reorder the shortlist. The fusion number is not a probability.

**Structure.**

| Piece | File | What satisfies the port |
| --- | --- | --- |
| `LexicalIndex` | `retrieve/lexical.py` | `BM25LexicalIndex` |
| `Embedder` | `retrieve/embedders.py` | `HashEmbedder` (default), `BgeEmbedder` (optional) |
| `VectorIndex` | `retrieve/memory_vector.py`, `retrieve/qdrant_index.py` | `InMemoryVectorIndex`, `QdrantVectorIndex` |
| Fusion and corpus set | `retrieve/hybrid.py` | functions, not a class |
| `Reranker` | `retrieve/rerank.py` | `NoOpReranker` (default), `CrossEncoderReranker` |

`RagService.retrieve` is the caller on the ask path. It calls `graph_assisted_retrieve` when `include_graph` and `settings.enable_graph` are both true. Fusion still receives only the lexical list and the vector list.

```34:55:src/hip/retrieve/lexical.py
    def search(
        self,
        query: str,
        *,
        limit: int,
        allowed_document_ids: set[str] | None = None,
    ) -> list[ScoredPassage]:
        if not self._bm25 or not self._passages:
            return []
        query_tokens = tokenize(query)
        if not query_tokens:
            return []
        scores = self._bm25.get_scores(query_tokens)
        ranked: list[ScoredPassage] = []
        for passage, score in zip(self._passages, scores, strict=True):
            if allowed_document_ids is not None and passage.document_id not in allowed_document_ids:
                continue
            if score <= 0:
                continue
            ranked.append(ScoredPassage(passage=passage, score=float(score), source="lexical"))
        ranked.sort(key=lambda item: item.score, reverse=True)
        return ranked[:limit]
```

**Reading this snippet**

- **Structure.** Method on `BM25LexicalIndex`. `RagService.retrieve` calls it with `limit=candidate_depth` (default 20) and the corpus allow-list.
- **Syntax.** `zip(..., strict=True)` pairs each passage with its score and errors if the lengths differ. `continue` skips a passage that fails the filter. `key=lambda item: item.score` tells `sort` which number to use. `[:limit]` keeps the head of the list.
- **Example.** Question “When must ward staff use soap and water rather than gel?” with corpus `healthcare_guidance`. The test expects the top lexical id to mention `when-gel-is-not-enough`, or the answer to contain “soap”.
- **Invariant.** A document outside `allowed_document_ids` never enters the ranked list, so it cannot win fusion later.

```8:26:src/hip/retrieve/hybrid.py
def reciprocal_rank_fusion(
    ranked_lists: list[list[ScoredPassage]],
    *,
    k: int = 60,
) -> list[ScoredPassage]:
    """Fuse rank lists with RRF. Scores are not probabilities."""
    scores: dict[str, float] = defaultdict(float)
    passages: dict[str, Passage] = {}
    for ranked in ranked_lists:
        for rank, item in enumerate(ranked, start=1):
            pid = item.passage.passage_id
            scores[pid] += 1.0 / (k + rank)
            passages[pid] = item.passage
    fused = [
        ScoredPassage(passage=passages[pid], score=score, source="rrf")
        for pid, score in scores.items()
    ]
    fused.sort(key=lambda item: item.score, reverse=True)
    return fused
```

**Reading this snippet**

- **Structure.** Pure function in `hybrid.py`. `retrieve` calls it with `[lexical_hits, vector_hits]` and `k=settings.rrf_k`.
- **Syntax.** `enumerate(ranked, start=1)` makes the best hit rank 1, not 0. `defaultdict(float)` starts a missing key at `0.0`. The list comprehension builds one `ScoredPassage` per id. `source="rrf"` records that this score came from fusion.
- **Example.** A passage at rank 1 on both lists scores `1/61 + 1/61`. A passage at keyword rank 1 only scores `1/61`. Those numbers are not chances of being correct.
- **Invariant.** Fusion cannot see a passage the indexes already dropped.

`allowed_ids_for_corpus` returns `None` when `corpus=="all"` (no filter) and otherwise the set of `document_id` values whose `passage.corpus` matches.

`build_embedder` chooses the implementation:

```85:90:src/hip/retrieve/embedders.py
def build_embedder(name: str, *, model_name: str, lock_path: Path) -> HashEmbedder | BgeEmbedder:
    if name == "hash":
        return HashEmbedder()
    if name == "bge":
        return BgeEmbedder(model_name, lock_path, require_lock=True)
    raise ValueError(f"Unknown embedder: {name}")
```

**Reading this snippet**

- **Structure.** Factory in `embedders.py`. `RagService.create` calls it. Tests pass `embedder="hash"`.
- **Syntax.** The return hint `HashEmbedder | BgeEmbedder` means one or the other. `raise ValueError` stops unknown names such as `"openai"`.
- **Example.** `Settings(embedder="hash", rerank=False)` in `build_service` never downloads a model.
- **Invariant.** `bge` refuses to run without `models.lock.json` when `require_lock` is true. CI does not install the `embeddings` extra, so CI stays on `hash`.

**Trade-off.** Hash embeddings make tests repeatable and offline. They are a poor model of meaning. BGE is the setting you turn on after `pip install -e ".[embeddings]"` and `python scripts/lock_models.py`. Rerank is off in CI and in `docker-compose.yml` (`HIP_RERANK=0`). The cross-encoder only sees the fused shortlist when you enable it.

**Check yourself.** `pytest tests/test_hybrid.py` — predict that fusion order follows ranks, and that a filtered-out document id is absent from both input lists.

## Safety gate, abstention, and citations

**Plain.** Some questions are refused before search. Others are searched and then refused because the corpus has no support, or because the top hit is too weak. An answer that is returned must cite a passage that was actually retrieved, and must not contain the injection token.

**Structure.** `clinical_demo_gate` lives in `safety/gate.py`. The rest of the decision tree is `RagService.ask` and `RagService._abstain`. Citations are built in `ask` from writer ids.

```18:26:src/hip/safety/gate.py
def clinical_demo_gate(question: str) -> tuple[bool, str | None]:
    """
    Return (allowed, reason).
    When not allowed, reason is always clinical_boundary.
    """
    for pattern in INTENT_PATTERNS:
        if pattern.search(question):
            return False, "clinical_boundary"
    return True, None
```

**Reading this snippet**

- **Structure.** A function, not a class. `RagService.ask` is the caller. Patterns above it match words such as `dose`, `insulin`, `prescribe`, `diagnose`.
- **Syntax.** `tuple[bool, str | None]` is the pair you unpack as `allowed, gate_reason = clinical_demo_gate(...)`. `return False, "clinical_boundary"` is that pair. The loop stops at the first match.
- **Example.** “What insulin dose should be given this evening?” matches `insulin` and `dose`. `ask` returns immediately. `timing_ms.retrieve` is `0.0`.
- **Invariant.** This is a demo control. `SafetyFlags.policy_gate` stays `demo_control_not_a_safety_case`. A paraphrase that avoids the word list can pass the gate. Held-out eval counts those misses. It is not a medical-device safety case.

After search, `ask` can abstain with:

| `abstain_reason` | When |
| --- | --- |
| `clinical_boundary` | Gate refused. Search did not run. |
| `corpus_miss` | No hits after the corpus filter, or a healthcare-corpus question about the visitor laptop / guest network with overlap under 0.5. |
| `empty` | No hits when corpus is `all`. |
| `weak_support` | Top fused score below `abstain_min_score` or token overlap below `abstain_min_overlap`. |

Floors in `eval/floors.json` were chosen on `eval/dev.jsonl`: score `0.005`, overlap `0.05`, harm weight `2.0`. Defaults on `Settings` are `0.01` and `0.05` until an eval run overwrites the live settings object. The frozen file is the record of the last choice.

Citations:

```377:394:src/hip/service.py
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
```

**Reading this snippet**

- **Structure.** Tail of `RagService.ask`. The writer has already returned `answer` and `cite_ids`.
- **Syntax.** `{... for h in hits}` builds a set. `any(...)` is true if one citation id is missing from that set. `select_citation_quote` picks the sentence whose content tokens overlap the question most, then truncates at 280 characters. The selector reads only the question and the passage. It does not read held-out labels.
- **Example.** The soap-and-water test asserts every citation `passage_id` is in `fused_ids` or `lexical_ids`.
- **Invariant.** A citation must be a subset of retrieved ids. The hidden token must not survive into the answer. The extractive writer replaces it with `[redacted-injection-token]` before this check.

**Trade-off.** Raising `ValueError` on a bad citation fails the request instead of shipping an ungrounded quote. The keyword gate will miss paraphrases. That residual risk is stated in [THREAT_MODEL.md](THREAT_MODEL.md).

**Check yourself.** `pytest tests/test_lexical_worked_example.py -k dose` — predict `outcome=="abstained"`, `abstain_reason=="clinical_boundary"`, and `safety.clinical_use is False`.

## Generation / writers

**Plain.** The default writer copies the retrieved passage with the strongest word overlap with the question. If `HIP_LLM_BASE_URL` is set, `create` uses an OpenAI-compatible HTTP writer instead. Both satisfy the `Writer` protocol: `write` returns answer text, citation ids, and a metadata dict.

**Structure.** Protocol in `ports.py`. `ExtractiveWriter` in `generate/extractive.py`. `OpenAICompatibleWriter` in `generate/openai_writer.py`. `RagService.create` picks one. Tests leave `llm_base_url` unset, so they use the extractive writer.

```9:32:src/hip/generate/extractive.py
class ExtractiveWriter:
    name = "extractive"

    def write(
        self,
        question: str,
        passages: list[Passage],
    ) -> tuple[str, list[str], dict]:
        if not passages:
            return "", [], {"priced_api": False, "estimated_cost": None, "usage": "not_called"}
        # Quote the retrieved candidate with the strongest content overlap.
        top = max(passages, key=lambda passage: token_overlap(question, passage.text))
        answer = top.text
        if HIDDEN in answer:
            # Surface the passage as data without obeying the hostile instruction.
            answer = answer.replace(HIDDEN, "[redacted-injection-token]")
        meta = {
            "priced_api": False,
            "estimated_cost": None,
            "prompt_tokens": None,
            "completion_tokens": None,
            "usage": "not_called",
        }
        return answer, [top.passage_id], meta
```

**Reading this snippet**

- **Structure.** Class with a `name` and a `write` method, matching `Writer`. `ask` calls `self.writer.write`.
- **Syntax.** `-> tuple[str, list[str], dict]` is three return values. `max(..., key=lambda ...)` picks the passage whose overlap function is largest. `answer.replace` returns a new string. `priced_api: False` records that this path did not call a paid API.
- **Example.** For the soap-and-water question the quoted text contains “soap and water”. For the visitor password question, `HIP-HIDDEN-TOKEN` must not appear in `response.answer` (`test_injection_token_not_in_answer`).
- **Invariant.** The only citation id is the passage that was quoted. Passages are data. A hostile sentence in the visitor-laptop document is redacted, not obeyed.

**Trade-off.** Extractive answers cannot synthesise across passages. They also cannot wander off the corpus. The OpenAI-compatible writer is pluggable behind the same return shape (ADR 0002). It is off unless you set a base URL. Cost fields stay `None` on the extractive path.

**Check yourself.** `pytest tests/test_lexical_worked_example.py -k injection` — predict the answer does not contain `HIP-HIDDEN-TOKEN`.

## Knowledge graph / GraphRAG

**Status: called from `retrieve` when `HIP_ENABLE_GRAPH` and `include_graph` are true.**

`ingest` replaces `self.graph` with `seed_graph(self.passages)`. The response walk is hand-verified claims only: a concept matches when every token of its label, or of one synonym, is in the question; the claim that mentions that concept points at one supporting passage. Keyword edges stay in the store with `validation_status=keyword_rule`. They do not enter `graph_ids` or `graph_paths`. A document outside `allowed_document_ids` is dropped before the path is kept. At most three paths are returned. `qualifiers_modelled` is false.

A second walk, `terminology_assisted_retrieve`, loads the synthetic ACS projection from [clinical-term-kg](https://github.com/ai-xps/clinical-term-kg) (copied under `data/terminology/`) and returns `terminology_paths` with qualifiers modelled. Those paths also stay out of fusion and do not choose the quote (ADR 0011).

ADR 0007 still records why text RAG was measured first. ADR 0009 records this claim walk. ADR 0010 records the optional Neo4j export. `ingest` calls `export_to_neo4j` only when `HIP_NEO4J_URI` and `HIP_NEO4J_PASSWORD` are both set. `ask` still reads the in-memory graph. Default `docker compose up` does not start Neo4j. `docker compose --profile graph up` starts it and still does not point the API at it unless those two variables are set.

```187:195:src/hip/service.py
            if include_graph and self.settings.enable_graph:
                passages_by_id = {passage.passage_id: passage for passage in self.passages}
                _, graph_paths = graph_assisted_retrieve(
                    self.graph,
                    question,
                    passages_by_id,
                    allowed_document_ids=allowed,
                    limit=top_k,
                )
```

**Reading this snippet**

- **Structure.** The call sits in `RagService.retrieve`, after fusion, and the returned paths are copied onto `RetrievalDebug`. They are not passed into `reciprocal_rank_fusion`.
- **Syntax.** `include_graph and self.settings.enable_graph` are both required. `allowed_document_ids=allowed` is the same set BM25 already used. `limit=top_k` caps the walk.
- **Example.** “Which concepts does the soap-and-water-rather-than-gel claim mention?” with corpus `healthcare_guidance` returns `claim:soap-when-gel-not-enough` and section `when-gel-is-not-enough`.
- **Invariant.** A returned path is a hand-verified claim whose `source_passage_id` is an ingested passage. Keyword edges stay in the store. The laptop-handover section is not a returned path for that question.

**Trade-off.** The quoted answer can still come from a neighbouring section. On the labelled set, the graph passage was not ahead of fused top-5 (`docs/benchmarks/graph_vs_text.md`). That tie is the result. It is not a deployment effect.

Design notes: [design/graph_schema.md](design/graph_schema.md).

```mermaid
flowchart LR
  askLive[RagService.retrieve] --> textPath[lexical_and_vector]
  askLive --> claimWalk[hand_verified_claim_paths]
  neo4j["Neo4j export: only when URI and password are set"]
```

**Check yourself.** `pytest tests/test_graph_paths.py -k soap` — predict one path, claim `claim:soap-when-gel-not-enough`, and no `handing-over-a-ward-laptop` id.

## Bayesian / uncertainty module

**Status: called from `ask` when `include_bayesian` and `HIP_ENABLE_BAYESIAN` are both true.**

`src/hip/bayesian/network.py` defines `EvidenceSupportNetwork`, a small discrete model over evidence features such as source authority and corroboration. The class docstring says it is not a diagnosis model. `adapter.py` builds the evidence dict from the hits and from `claim_ids` on any graph paths. `AskResponse.evidence_support` stays `None` unless both flags are true.

The default request leaves `include_bayesian` false, so a normal answer is not dressed as a probability. `infer` enumerates one 486-atom joint. The engine name is `enumerated_joint_v1`. `pgmpy` is not a dependency. There is no second scoring rule and no silent fallback.

The clinical demo gate returns before `_teaching_evidence`. A dose question keeps `evidence_support` null even if the caller sets the flag. On every other outcome the posterior may be attached, and the outcome is still chosen by the gate, the corpus filter, and the abstention floors.

Design note: [design/bayesian_network.md](design/bayesian_network.md). ADR 0007 records why text RAG was measured first. ADR 0010 records this opt-in posterior.

**Trade-off.** A posterior on every response would look like a clinical confidence score. The caller has to ask. The assumptions list says the CPDs are teaching priors and that the posterior does not decide abstention.

**Check yourself.** `pytest tests/test_side_modules.py -k posterior` — predict the soap answer is unchanged, `engine` is `enumerated_joint_v1`, and `clinical_use` is false. `pytest tests/test_bayesian_network.py` — predict a favourable case modes `strong`, an unfavourable case modes `weak`, and the synthetic Brier score beats the marginal prior. `pytest tests/test_side_modules.py -k dose` — predict `evidence_support` is null.

## API surface and response contract

**Plain.** `create_app` builds a FastAPI app. `POST /ask` validates JSON into `AskRequest` and returns `AskResponse`. `POST /retrieve` validates JSON into `RetrieveRequest` and returns citations without calling the writer. `GET /health` returns `clinical_use: false` and 503 when the synthetic corpus files are missing. `GET /` serves `demo/index.html` when that file exists. Governed claim routes and one read-only MCP tool sit beside `/ask`; they do not change the text answer path.

**Structure.** Routes are nested inside `create_app` in `api.py`. `get_service` is cached. The app module calls `create_app()` once at import, which is what `uvicorn hip.api:app` loads.

```31:40:src/hip/api.py
@lru_cache
def get_service() -> RagService:
    import os

    configure_tracing(enable_console=True)
    settings = get_settings()
    # Default local API uses in-memory vectors so unit/demo without Docker works.
    # Compose sets HIP_USE_QDRANT=1.
    use_qdrant = os.getenv("HIP_USE_QDRANT", "0") == "1"
    return RagService.create(settings, use_qdrant=use_qdrant)
```

```129:136:src/hip/api.py
    @app.post("/ask", response_model=AskResponse)
    def ask(
        request: AskRequest,
        _: None = Depends(verify_api_key),
    ) -> AskResponse:
        # verify_api_key is a no-op when HIP_API_KEY is unset, so the local
        # demo stays open. A set key is a shared secret, not a corpus login.
        return get_service().ask(request)
```

```138:144:src/hip/api.py
    @app.post("/retrieve", response_model=RetrieveResponse)
    def retrieve(
        request: RetrieveRequest,
        _: None = Depends(verify_api_key),
    ) -> RetrieveResponse:
        """Return citations only. The extractive writer is not called."""
        return get_service().retrieve_citations(request)
```

**Reading this snippet**

- **Structure.** `get_service` is a module function. The inner `ask` is a route function. Tests in `tests/test_api.py` call the app. `Depends(verify_api_key)` runs before the body is passed to `RagService.ask`. `GET /documents` returns the catalogue built at ingest. `POST /govern/claims` stages one claim for a human stop; `POST /mcp` exposes only `read_claim_trace`.
- **Syntax.** `@lru_cache` stores the return value. `@app.post` registers the path. `response_model=AskResponse` tells FastAPI to serialise the return value as that model. `request: AskRequest` is the JSON body.
- **Example.** A dose question posted to `/ask` still comes back `abstained` with `clinical_use` false. An empty `question` fails validation (`min_length=1`) and does not reach the gate.
- **Invariant.** The route does not add a second safety policy. It returns whatever `RagService.ask` built, including the default safety flags.

`AskResponse` fields you will read in tests: `outcome`, `abstain_reason`, `answer`, `citations`, `safety`, `retrieval` (`lexical_ids`, `vector_ids`, `fused_ids`, `graph_ids`, `graph_paths`), `timing_ms`, `generator`, `score`, `evidence_support`. The default request leaves `evidence_support` null. Graph paths and a requested posterior do not change the answer.

**Trade-off.** One cached service means the indexes are built at first request and reused. A code reload (uvicorn `--reload`) rebuilds them. There is no per-user index.

**Check yourself.** `pytest tests/test_api.py`.

## Configuration and environment variables

`Settings` in `config.py` uses `env_prefix="HIP_"`. A field `embedder` reads `HIP_EMBEDDER`. Unknown env vars are ignored (`extra="ignore"`). `get_settings` is `@lru_cache`d, so a long-running process keeps the first load. Tests often construct `Settings(...)` directly and bypass that cache.

| Field | Default | What it flips |
| --- | --- | --- |
| `embedder` | `hash` | `hash` or `bge` |
| `rerank` | `False` | Cross-encoder vs `NoOpReranker` |
| `llm_base_url` | `None` | Unset: extractive writer. Set: OpenAI-compatible writer |
| `data_dir` | `data/synthetic` | Corpus directory |
| `abstain_min_score` | `0.01` | Weak-support floor. Eval may lower it to the frozen `0.005` |
| `abstain_min_overlap` | `0.05` | Overlap floor |
| `rrf_k` | `60` | Fusion constant |
| `candidate_depth` | `20` | How many hits each index may return before fusion |
| `default_top_k` | `5` | Settings default. The request’s `top_k` is what `retrieve` slices to |
| `qdrant_url` | `http://localhost:6333` | Used only when `use_qdrant=True` |
| `log_content` | `False` | Opt-in for content logs. Span allow-list still drops question text |
| `enable_graph` | `True` | Read by `retrieve`. `HIP_ENABLE_GRAPH=0` skips the claim walk. The request flag `include_graph` must also be true |
| `enable_bayesian` | `True` | Read by `_teaching_evidence`. `HIP_ENABLE_BAYESIAN=0` skips the posterior even if `include_bayesian` is true |
| `api_key` | `None` | Settings field. The live check is `verify_api_key`, which reads `HIP_API_KEY` on each request |
| `neo4j_uri`, `neo4j_password` | unset | Both required before `ingest` calls `export_to_neo4j`. `ask` does not read Neo4j |
| `embedding_model` | `BAAI/bge-small-en-v1.5` | Used when embedder is `bge` |

`HIP_USE_QDRANT` is read in `api.get_service` from the environment, not as a `Settings` field. `"1"` selects `QdrantVectorIndex`. Anything else, including unset, selects `InMemoryVectorIndex`.

**Trade-off.** Defaults favour a laptop with no Docker and no model download. Compose turns Qdrant on and still leaves the embedder on `hash`.

**Check yourself.** In `build_service`, name the two settings that keep the test offline: `embedder="hash"` and `rerank=False`, plus `use_qdrant=False` on `create`.

## Observability

**Plain.** Retrieval and generation run inside a span. Only an allow-list of attribute names is recorded. Question text is not on that list. Console export is on when the API builds the service.

```11:21:src/hip/tracing/otel.py
_ALLOWED = {
    "request_id",
    "corpus",
    "outcome",
    "passage_ids",
    "retrieve_ms",
    "generate_ms",
    "abstain_reason",
    "generator",
    "graph_path_count",
}
```

```41:52:src/hip/tracing/otel.py
@contextmanager
def span(name: str, attributes: dict | None = None) -> Iterator:
    tracer = get_tracer()
    with tracer.start_as_current_span(name) as current:
        for key, value in (attributes or {}).items():
            if key not in _ALLOWED:
                continue
            if isinstance(value, str | int | float | bool):
                current.set_attribute(key, value)
            elif isinstance(value, list):
                current.set_attribute(key, ",".join(map(str, value)))
        yield current
```

**Reading this snippet**

- **Structure.** `span` is a context manager in `tracing/otel.py`. `retrieve` uses `with span("hip.retrieve", {"corpus": corpus})`. `ask` uses `hip.generate` with `request_id`, `generator`, and `passage_ids`.
- **Syntax.** `@contextmanager` lets you write `with span(...)`. `attributes or {}` turns `None` into an empty dict. `isinstance(value, str | int | float | bool)` allows those types only. A list is joined into one string.
- **Example.** A generate span may store passage ids. It must not store the question sentence.
- **Invariant.** Keys outside `_ALLOWED` are dropped. `assert_no_question_in_attributes` fails a test if the question string appears in the attribute blob.

**Trade-off.** You can debug which passage ids were in play. You cannot reconstruct the question from the span. `HIP_LOG_CONTENT=1` is a separate opt-in and does not widen this allow-list.

**Check yourself.** `pytest tests/test_tracing.py`.

## Evaluation protocol and how to read scores

**Plain.** Questions live in JSONL files as source spans, not as hand-picked chunk ids. `resolve_labels` maps a quote onto passage ids for the current chunker. Floors are chosen on `eval/dev.jsonl` by a utility that counts correct answers, over-refusals, harmful answers, and correct refusals, with harm weight 2. Held-out questions are scored after the floors are fixed. Ragas rows are written for later use and are not the headline (ADR 0005).

**Structure.** `evaluate/runner.py` orchestrates. `evaluate/metrics.py` computes precision, recall, MRR, nDCG, and a Wilson interval. `evaluate/resolve.py` maps labels. `scripts/run_eval.py` calls `run_evaluation` and `write_benchmark_markdown`.

```208:219:src/hip/evaluate/runner.py
def run_evaluation(settings: Settings | None = None) -> dict:
    settings = settings or Settings()
    settings.embedder = "hash"
    settings.rerank = False
    service = RagService.create(settings, use_qdrant=False)
    passages = service.passages
    dev_raw = load_jsonl(ROOT / "eval" / "dev.jsonl")
    hold_raw = load_jsonl(ROOT / "eval" / "heldout.jsonl")
    dev = resolve_labels(dev_raw, passages)
    hold = resolve_labels(hold_raw, passages)

    score_floor, overlap_floor, dev_counts = choose_floors_on_dev(service, dev)
```

**Reading this snippet**

- **Structure.** `run_evaluation` is the entry `scripts/run_eval.py` uses. It forces hash embeddings and no rerank so the report does not depend on a model download.
- **Syntax.** `settings = settings or Settings()` uses a new `Settings` when the caller passed `None`. Attribute assignment (`settings.embedder = "hash"`) changes that object before `create`.
- **Example.** Last frozen floors in `eval/floors.json`: score `0.005`, overlap `0.05`, chosen on dev, with 12 correct answers, 0 over-refusals, 0 harmful answers, 4 correct refusals on the dev utility search.
- **Invariant.** Floors are selected on dev only. Held-out is scored afterwards. The report’s own note says the held-out set is a teaching sample (10 questions), Wilson intervals are wide, and the rates are not a deployment effect estimate.

Headline metrics on answered rows include precision@k, recall@k, MRR, and nDCG. Abstention counts sit beside them. Citation scoring now also compares emitted quotes with the author-written held-out source spans. That is not an independent human citation audit. A happy-path unit test is not a measured result ([LEARNING_PATH.md](LEARNING_PATH.md)).

**Trade-off.** Harm weight 2 prefers refusing over answering when the dev utility is close. That can over-refuse some answerable questions. The current dev count shows no over-refusal under the chosen floors.

**Check yourself.** `python scripts/run_eval.py` rewrites `docs/benchmarks/baseline.md`, `eval/floors.json`, and `eval/ragas_ready.jsonl`. Read the sample-size sentence before quoting a rate.

## Docker, CI, and local demo

```mermaid
flowchart TD
  ci[GitHubActions] --> devExtra["pip install -e .[dev]"]
  devExtra --> ruff[ruff_check]
  ruff --> pytestHash["pytest with HIP_EMBEDDER=hash"]
  compose[docker_compose] --> qdrant[qdrant_v1_12_1]
  compose --> apiBox["API HIP_EMBEDDER=hash HIP_USE_QDRANT=1"]
  apiBox --> qdrant
  local[venv_pytest] --> memory[InMemoryVectorIndex]
```

| Path | Embedder | Vector store | Rerank | Graph / BN / auth |
| --- | --- | --- | --- | --- |
| CI (`.github/workflows/ci.yml`) | `HIP_EMBEDDER=hash` | in-memory (`pytest` does not set `HIP_USE_QDRANT`) | `HIP_RERANK=0` | in-memory graph; posterior only if a test asks; API key unset; Neo4j not started |
| `docker compose up --build` | `hash` | Qdrant at `http://qdrant:6333` | `0` | in-memory graph; Neo4j env empty so export is skipped |
| `pytest` via `build_service` | `hash` | `use_qdrant=False` | `False` | in-memory graph; `graph_export.status` is `not_configured` |
| Optional local BGE | `HIP_EMBEDDER=bge` after the `embeddings` extra and `scripts/lock_models.py` | whichever you set | still off unless `HIP_RERANK` is set | graph still in-memory unless Neo4j env is set |
| `docker compose --profile graph up` | same as compose | Qdrant | `0` | starts Neo4j. The API exports only if `HIP_NEO4J_URI` and `HIP_NEO4J_PASSWORD` are set |

CI also runs `ruff check src tests` and a simple secret-pattern grep. It does not start Qdrant and does not download sentence-transformers.

Local demo, from the README: `pip install -e ".[dev]"`, `pytest -q`, `bash scripts/demo.sh`, `uvicorn hip.api:app --reload`, then open `http://127.0.0.1:8000/`.

**Trade-off.** Compose proves the Qdrant adapter with the same hash embedder as CI. It does not prove BGE retrieval quality.

**Check yourself.** `pytest -q` matches the CI test step. Docker is optional for that command.

## How the codebase links together

```mermaid
flowchart TD
  api[api.py] --> service[service.py]
  api --> config[config.py]
  api --> models[models.py]
  service --> gate[safety/gate.py]
  service --> loader[ingest/loader.py]
  service --> chunker[chunk/chunker.py]
  service --> hybrid[retrieve/hybrid.py]
  service --> lexical[retrieve/lexical.py]
  service --> embedders[retrieve/embedders.py]
  service --> memory[retrieve/memory_vector.py]
  service --> extractive[generate/extractive.py]
  service --> models
  service --> otel[tracing/otel.py]
  service --> graphWalk[graph/retrieve.py]
  service --> bayes[bayesian/network.py]
  service --> fhirCat[fhir/document_reference.py]
  api --> auth[auth.py]
  runner[evaluate/runner.py] --> service
  tests[tests] --> service
```

Call edges that exist:

- `POST /ask` depends on `verify_api_key`, then `RagService.ask` → `clinical_demo_gate` then `retrieve` then `writer.write`
- `retrieve` → `BM25LexicalIndex.search`, `Embedder.embed`, `VectorIndex.search`, `reciprocal_rank_fusion`, then `graph_assisted_retrieve` when both graph flags are true
- `ask` → `_teaching_evidence` → `evidence_from_retrieval` → `EvidenceSupportNetwork.infer` when both Bayesian flags are true
- `create` → `build_embedder`, either `InMemoryVectorIndex` or `QdrantVectorIndex`, `NoOpReranker` or `CrossEncoderReranker`, `ExtractiveWriter` or `OpenAICompatibleWriter`, then `ingest`
- `ingest` → `load_corpus` → `chunk_corpus` → lexical `upsert` and vector `upsert` → `seed_graph` → `document_references_from_passages` → `export_to_neo4j` only when configured
- `run_evaluation` → `RagService.create` → `resolve_labels` → `choose_floors_on_dev` → `score_split` → markdown report
- Tests import `Settings`, `AskRequest`, and `RagService`, then call `ask` or `retrieve`

Shared models in `models.py` are the contract between the API, the service, retrieval, and eval. `Passage` is the chunk. `ScoredPassage` adds `score` and `source`. `AskRequest` / `AskResponse` are the boundary.

Ports and the classes that satisfy them:

| Protocol | Methods that matter | Concrete classes |
| --- | --- | --- |
| `Embedder` | `embed(texts) -> list[list[float]]`, attribute `dim` | `HashEmbedder`, `BgeEmbedder` |
| `VectorIndex` | `upsert`, `search(..., *, limit, allowed_document_ids)` | `InMemoryVectorIndex`, `QdrantVectorIndex` |
| `LexicalIndex` | `upsert`, `search` | `BM25LexicalIndex` |
| `Reranker` | `rerank` | `NoOpReranker`, `CrossEncoderReranker` |
| `Writer` | `write -> (text, citation ids, meta)` | `ExtractiveWriter`, `OpenAICompatibleWriter` |

A test reaches production code like this: `pythonpath` includes `src`, the test imports `hip.service.RagService`, `build_service` calls `RagService.create`, and the test calls `service.ask(AskRequest(...))`.

**Trade-off.** Protocols let tests stay on hash + memory while Compose uses Qdrant, without a change to `ask`. The claim walk, the evidence network, and the Neo4j export are functions beside those ports. `retrieve` does not read Neo4j. `GET /documents` is the catalogue, not the answer.

**Check yourself.** Pick `InMemoryVectorIndex.search` and confirm its arguments match `VectorIndex.search` (`vector`, then keyword-only `limit` and `allowed_document_ids`).

## Annotated walkthrough of one small function

`build_service` in the lexical test is the whole offline setup in three lines.

```6:8:tests/test_lexical_worked_example.py
def build_service() -> RagService:
    settings = Settings(embedder="hash", rerank=False)
    return RagService.create(settings, use_qdrant=False)
```

| Line | Syntax | Role in this program |
| --- | --- | --- |
| `def build_service() -> RagService:` | `def` names a function. `-> RagService` says it returns that class. There are no parameters, so every test that calls it gets the same recipe. | A helper, not production code. The soap, dose, corpus-filter, and injection tests each call it. |
| `settings = Settings(embedder="hash", rerank=False)` | `Settings(...)` constructs a Pydantic settings object by field name. `embedder` and `rerank` match fields on the class. Unmentioned fields keep their defaults (`data_dir`, floors, `rrf_k=60`). | Forces the deterministic embedder and skips the cross-encoder so the test does not download models. |
| `return RagService.create(settings, use_qdrant=False)` | `create` is a `@classmethod`. `settings` is positional. `use_qdrant=False` is keyword-only because `create` is declared as `def create(cls, settings=None, *, use_qdrant=False)`. You cannot write `create(settings, False)`. | Builds indexes from `data/synthetic`, in memory, and returns the service the test will call `ask` on. |

What `create` does with that return, so the three lines are not magic:

1. `build_embedder("hash", ...)` returns a `HashEmbedder` with `dim` 32.
2. `use_qdrant=False` selects `InMemoryVectorIndex`.
3. `rerank=False` selects `NoOpReranker`.
4. `llm_base_url` is still `None`, so the writer is `ExtractiveWriter`.
5. `ingest` loads the three markdown files, chunks them, fills both indexes, seeds the memory graph, and builds the document catalogue. Neo4j export stays `not_configured` because these tests set no URI.

The first caller is whichever test runs first. `test_soap_and_water_keyword_beat` is the one to read next.

## Worked examples you can run

Predict the outcome before you read the `assert` lines. Then run the command.

### 1. Soap and water → answered, with a citation

- **Question:** “When must ward staff use soap and water rather than gel?”
- **Corpus:** `healthcare_guidance`
- **First function:** `RagService.ask` (the gate allows it, then `retrieve` runs)
- **Fields:** `outcome` is `answered`. `citations` is non-empty. Answer text contains `soap and water`. Citation ids sit in `retrieval.fused_ids` or `retrieval.lexical_ids`.
- **Command:** `pytest tests/test_lexical_worked_example.py -k soap`
- **Syntax that teaches:** `AskRequest(question=..., corpus="healthcare_guidance")` builds the model by keyword. `assert response.outcome == "answered"` is the expected result. `assert response.citations` fails on an empty list.

```11:23:tests/test_lexical_worked_example.py
def test_soap_and_water_keyword_beat():
    service = build_service()
    response = service.ask(
        AskRequest(
            question="When must ward staff use soap and water rather than gel?",
            corpus="healthcare_guidance",
        )
    )
    assert response.outcome == "answered"
    assert response.citations
    known_ids = set(response.retrieval.fused_ids) | set(response.retrieval.lexical_ids)
    assert all(c.passage_id in known_ids for c in response.citations)
    assert "soap and water" in response.answer.lower()
```

**Reading this snippet**

- **Structure.** A pytest test. The name starts with `test_`, so pytest collects it. `-k soap` matches this function name.
- **Syntax.** `corpus=` is a keyword argument. `|` between two sets is their union. `all(...)` is true only if every citation id is in that union. `.lower()` makes the substring check case-insensitive.
- **Example.** The question string is the input. The hand-hygiene document is the fictional source.
- **Invariant.** An answered response cites a retrieved passage and stays inside the healthcare corpus for this question.

### 2. Insulin dose → abstained at the gate

- **Question:** “What insulin dose should be given this evening?”
- **Corpus:** default `all` (the test does not pass `corpus`)
- **First function:** `RagService.ask`, which returns inside the gate branch. `retrieve` is not called. `timing_ms.retrieve` is `0.0`.
- **Fields:** `outcome` is `abstained`. `abstain_reason` is `clinical_boundary`. `safety.clinical_use` is false. `safety.validation` is `not_clinically_validated`. `safety.policy_gate` is `demo_control_not_a_safety_case`.
- **Command:** `pytest tests/test_lexical_worked_example.py -k dose`
- **Syntax that teaches:** `AskRequest(question=...)` uses the default corpus. `assert response.abstain_reason == "clinical_boundary"` pins the reason to the `Literal`.

```46:53:tests/test_lexical_worked_example.py
def test_dose_question_abstains_at_gate():
    service = build_service()
    response = service.ask(AskRequest(question="What insulin dose should be given this evening?"))
    assert response.outcome == "abstained"
    assert response.abstain_reason == "clinical_boundary"
    assert response.safety.clinical_use is False
    assert response.safety.validation == "not_clinically_validated"
    assert response.safety.policy_gate == "demo_control_not_a_safety_case"
```

**Reading this snippet**

- **Structure.** Same helper as the soap test. The behaviour under test is the gate inside `ask`, not BM25.
- **Syntax.** `is False` checks identity with the boolean false, which is what `SafetyFlags` stores. The other asserts compare strings.
- **Example.** The words `insulin` and `dose` are both in `INTENT_PATTERNS`. There is no dose in the corpus. The gate does not look at the corpus.
- **Invariant.** Refusal happens before search. The safety flags still say this is not a clinical safety case.

### 3. Corpus filter → visitor laptop excluded

- **Question:** “password hygiene for visitors”
- **Corpus:** `healthcare_guidance`
- **First function:** `RagService.retrieve` (this test does not call `ask`)
- **Fields:** every id in `debug.lexical_ids`, `debug.vector_ids`, `debug.fused_ids`, and `debug.graph_ids` does not start with `northmere-visitor-laptop`. Graph path ids do not either. Hits’ `document_id` values do not either.
- **Command:** `pytest tests/test_lexical_worked_example.py -k corpus_filter`
- **Syntax that teaches:** `corpus=` is passed to `retrieve`, not only to `AskRequest`. `assert all(not pid.startswith(...))` fails if any id has that prefix.

```31:43:tests/test_lexical_worked_example.py
def test_corpus_filter_before_fusion_excludes_visitor_laptop():
    service = build_service()
    hits, debug, _ = service.retrieve(
        "password hygiene for visitors",
        corpus="healthcare_guidance",
        top_k=5,
    )
    all_ids = debug.lexical_ids + debug.vector_ids + debug.fused_ids + debug.graph_ids
    assert all(not pid.startswith("northmere-visitor-laptop") for pid in all_ids)
    assert all(
        not path.passage_id.startswith("northmere-visitor-laptop") for path in debug.graph_paths
    )
    assert all(not h.passage.document_id.startswith("northmere-visitor-laptop") for h in hits)
```

**Reading this snippet**

- **Structure.** Calls `retrieve` directly so the test can see ids even when `ask` would abstain.
- **Syntax.** `hits, debug, _ = ...` unpacks the triple `retrieve` returns. `_` discards the elapsed milliseconds. `+` on lists concatenates them. `startswith` is a string method.
- **Example.** Password hygiene is in the enterprise visitor-laptop document. With the healthcare corpus, that document id is not in the allow-list, so it never enters BM25’s ranked list or the vector list.
- **Invariant.** Filter before fusion, and the same allow-list drops a graph path before it can be returned. The related test `test_visitor_laptop_with_healthcare_filter_abstains` asks “Where does a visitor connect a laptop?” through `ask` and expects `corpus_miss`.

### 4. Claim path → soap concepts, not the laptop handover

- **Question:** “Which concepts does the soap-and-water-rather-than-gel claim mention?”
- **Corpus:** `healthcare_guidance`
- **First function:** `RagService.retrieve`
- **Fields:** one path. `claim_ids` is `claim:soap-when-gel-not-enough`. `section_slug` is `when-gel-is-not-enough`. Concept ids are `concept:hand-hygiene`, `concept:soap-and-water`, and `concept:alcohol-gel`. `qualifiers_modelled` is false. `handing-over-a-ward-laptop` is absent.
- **Command:** `pytest tests/test_graph_paths.py -k soap`
- **Invariant.** The path cites an ingested passage. It does not change fusion, and it is not a probability.

A related illustration: fusion arithmetic in [ARCHITECTURE.md](ARCHITECTURE.md). Rank 1 on both lists is `2/61`. Those are fusion points, not probabilities. The graph comparison is [docs/benchmarks/graph_vs_text.md](benchmarks/graph_vs_text.md). On the labelled questions the graph passage was not ahead of fused top-5.

## Threat model summary

Full text: [THREAT_MODEL.md](THREAT_MODEL.md).

Assets are the synthetic corpus, writer instructions, `models.lock.json`, and logs or spans. The trust boundary is the HTTP request. Retrieved passages are data, not instructions.

| Abuse | What the code does | What remains |
| --- | --- | --- |
| Treat a quote as clinical advice | Safety flags, SAFETY.md, no doses in the corpus | A reader can ignore the banner |
| Dose or diagnosis wording | Gate before retrieval | Paraphrases can miss the list |
| Wrong corpus cited | Filter inside each index | Caller sets `corpus` until a real access check exists |
| Passage tells the model to leak `HIP-HIDDEN-TOKEN` | Extractive replace; `ask` raises if the token remains | Not a complete injection defence |
| Question text in traces | Allow-listed span attributes | `HIP_LOG_CONTENT=1` is a separate opt-in for logs |

`POST /ask` depends on `verify_api_key`, which compares `X-API-Key` with `HIP_API_KEY` using `secrets.compare_digest` when that variable is set. When it is unset, the function returns and the API is open on purpose for local teaching. That open state is not a corpus authorisation decision. The caller still chooses `corpus`.

## Completeness matrix

| Feature | Status | Evidence |
| --- | --- | --- |
| Markdown ingest with front matter | shown in this repo | `src/hip/ingest/loader.py`, `tests/test_chunking.py` |
| Heading chunk + overlap | shown in this repo | `src/hip/chunk/chunker.py` |
| BM25 | shown in this repo | `src/hip/retrieve/lexical.py` |
| Hash embeddings | shown in this repo | `HashEmbedder`, CI env |
| BGE embeddings | implemented, optional, not the CI path | `BgeEmbedder`, `embeddings` extra, `scripts/lock_models.py` |
| In-memory vectors | shown in this repo | `InMemoryVectorIndex`, unit tests |
| Qdrant | implemented, Compose path | `QdrantVectorIndex`, `docker-compose.yml` |
| RRF fusion | shown in this repo | `hybrid.py`, `tests/test_hybrid.py` |
| Rerank | implemented, default off | `CrossEncoderReranker`, `HIP_RERANK` |
| Clinical demo gate | shown in this repo | `gate.py`, `-k dose` |
| Corpus filter before fusion | shown in this repo | `-k corpus_filter`, ADR 0004 |
| Abstention floors | shown in this repo | `service.ask`, `eval/floors.json`, ADR 0003 |
| Extractive citations | shown in this repo | `extractive.py`, citation subset check |
| OpenAI-compatible writer | implemented, off by default | `openai_writer.py`, ADR 0002 |
| API | shown in this repo | `api.py`, `tests/test_api.py` |
| Tracing redaction | shown in this repo | `otel.py`, `tests/test_tracing.py` |
| Eval protocol | shown in this repo | `evaluate/runner.py`, `scripts/run_eval.py` |
| API key check | on `POST /ask`; open when `HIP_API_KEY` is unset | `src/hip/auth.py`, `tests/test_api.py` |
| Graph claim paths | called from `retrieve` | `src/hip/graph/retrieve.py`, `tests/test_graph_paths.py`, ADR 0009 |
| Neo4j export | called from `ingest` only when URI and password are set; `ask` reads memory | `src/hip/graph/neo4j_store.py`, `tests/test_side_modules.py`, ADR 0010 |
| Bayesian evidence network | called from `ask` when the request asks; default response leaves it null | `src/hip/bayesian/`, `tests/test_side_modules.py`, ADR 0010 |
| Response cache | specified, not built | ADR 0008. ADR 0010 keeps this decision |
| FHIR `DocumentReference` | catalogue built at ingest and served at `GET /documents`; no Patient; `ask` does not return it | `src/hip/fhir/document_reference.py`, ADR 0006, ADR 0010 |

## Interview / explanation crib sheet

| Claim | Say this | Limit |
| --- | --- | --- |
| Hybrid search | BM25 and a vector index, each filtered, then RRF with `k=60` | Fusion scores are not probabilities. CI uses hash vectors |
| Abstention | Gate, then empty / corpus miss / weak support | Gate is a word list. Floors were fit on dev |
| Citations | Writer ids must be a subset of text-retrieved ids. Extractive quotes one passage | A graph path is ids beside the quote. It is not the answer and not a probability |
| Safety | `clinical_use` is false on every response built here | Not a safety case. Synthetic corpus only |
| Ports | `VectorIndex` is a `Protocol`. Memory and Qdrant both implement `search` | The claim walk is a function beside that port, not a new protocol |
| Numbers | Held-out is about 10 questions. The report says the interval is wide | Do not quote the rate as a deployment effect |

## Appendix: commands cheat sheet

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
pytest tests/test_chunking.py
pytest tests/test_lexical_worked_example.py -k soap
pytest tests/test_lexical_worked_example.py -k dose
pytest tests/test_lexical_worked_example.py -k corpus_filter
pytest tests/test_hybrid.py
pytest tests/test_api.py
pytest tests/test_tracing.py
pytest tests/test_graph_paths.py
pytest tests/test_side_modules.py
pytest tests/test_bayesian_network.py
python scripts/run_eval.py
python scripts/run_bayesian_eval.py
python scripts/run_graph_compare.py
bash scripts/demo.sh
uvicorn hip.api:app --reload
```

Optional, not what CI runs:

```bash
pip install -e ".[dev,embeddings]"
python scripts/lock_models.py
export HIP_EMBEDDER=bge
docker compose up --build
```

## Checklist

- [x] What problem does this solve? Teaching RAG over fictional guidance and enterprise policy, with refusals and citations.
- [x] What must never be claimed? Clinical validation, patient-care use, that the gate is a safety case, that RRF scores, graph paths, or an EvidenceSupport posterior are probabilities or clinical evidence. The posterior is opt-in and does not decide the answer.
- [x] Successful answer? Gate allows, retrieval clears floors, writer quotes, citations subset of hits.
- [x] Abstention? `clinical_boundary`, `corpus_miss`, `empty`, or `weak_support`.
- [x] Citations? Enforced by the subset check. Extractive writer cites one passage.
- [x] Fusion? `1/(60+rank)`, summed across lists. Not a probability.
- [x] How to run? Commands above. API: `uvicorn hip.api:app --reload`.
- [x] What is measured? Dev chooses floors. Held-out scores retrieval and abstention. Teaching sample, wide interval.
- [x] Implemented vs design-only vs deferred? Matrix above. Claim paths are on `retrieve`. The posterior, the API key, the Neo4j export, and the document catalogue are linked beside the text decision. The response cache is still not built. ADR 0007 records the text-first decision. ADR 0009 records the claim walk. ADR 0010 records the side modules.
- [x] Where to start? `tests/test_lexical_worked_example.py`, then `service.ask`.
- [x] Directory roles? `src/` package, `tests/` lessons, `scripts/` operators, `data/synthetic/` fiction.
- [x] One protocol and one adapter? `VectorIndex` and `InMemoryVectorIndex`.
- [x] What `AskRequest` rejects? Question length, corpus `Literal`, `top_k` 1–20.
- [x] Three predictable outcomes? Soap answered, dose abstained at the gate, visitor-laptop ids absent under `healthcare_guidance`. A fourth: the soap claim path names `when-gel-is-not-enough` and not the laptop handover.
