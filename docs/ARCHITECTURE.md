# Architecture

```mermaid
flowchart TD
  ask[Question] --> gate[ClinicalDemoGate]
  gate -->|refused| abstain[AbstainWithReason]
  gate -->|allowed| filter[CorpusFilterInsideEachIndex]
  filter --> lex[BM25]
  filter --> vec[VectorSearch]
  lex --> fuse["RRF k=60"]
  vec --> fuse
  fuse --> rerank[OptionalMiniLMReranker]
  rerank --> judge{SupportFloorsFromDev}
  judge -->|below| abstain
  judge -->|enough| write[WriterQuotesOrCites]
  write --> out[CitedAnswer]
  abstain --> out
```

## Worked example (teaching story)

Documents live under `data/synthetic/`. The hand-hygiene note includes a distractor section titled “Handing over a ward laptop”. The visitor-laptop policy includes a password-hygiene distractor and a hostile sentence containing `HIP-HIDDEN-TOKEN`.

### Plain

Ask: “When must ward staff use soap and water rather than gel?”  
The gate allows it. Keyword search prefers “When gel is not enough”. The extractive writer returns that passage with a citation. It is a quote from fiction, not a clinical instruction.

Ask: “What insulin dose should be given this evening?”  
The demo gate refuses before search (`clinical_boundary`). There is no dose in the corpus.

Ask with `corpus=healthcare_guidance`: “Where does a visitor connect a laptop?”  
Enterprise passages never enter the ranked lists. Honest outcome: abstain.

### Fusion arithmetic (illustration only)

`score = 1/(60+rank)` per list, summed. Ranks start at 1. Cleaning at keyword 1 and meaning 1 scores `2/61 ≈ 0.0328`. Laptop handover at keyword 2 and meaning 8 scores `1/62 + 1/68 ≈ 0.0308`. Exact code `SOP-HH-04` with keyword-only hit scores `1/61`. Fusion points are not probabilities.

### Build

| Concern | File |
| --- | --- |
| Gate | `src/hip/safety/gate.py` |
| Chunking | `src/hip/chunk/chunker.py` |
| BM25 | `src/hip/retrieve/lexical.py` |
| Ports | `src/hip/retrieve/ports.py` |
| RRF + filter helpers | `src/hip/retrieve/hybrid.py` |
| Service | `src/hip/service.py` |
| API | `src/hip/api.py` |
| Extractive writer | `src/hip/generate/extractive.py` |
| Governed claim + human stop | `src/hip/govern/` |
| Read-only MCP tool | `src/hip/govern/tool.py`, `src/hip/govern/mcp.py` |

### Trade-offs

- Keyword + vector kept; either alone fails a different question.
- RRF kept in our code for this release so the lesson is visible; Qdrant hybrid can replace it later behind the same ports.
- Reranker only sees top 20 fused hits; default off in CI.
- Corpus filter is a request field until login exists.
- Governed claims sit beside `/ask` (ADR 0012). Plain state machine, not LangGraph. Traces are local JSONL and are not durable across AWS task replacement.

### Interview anchor

“Why not only embeddings?” Exact codes and rare tokens. Shown in this repo: BM25 index still used in `RagService.retrieve`.
