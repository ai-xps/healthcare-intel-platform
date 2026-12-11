# Growth map

Text RAG in this release is the permanent baseline. Later stages must beat it on the same labelled questions.

| Stage | Status | Entry ticket |
| --- | --- | --- |
| Text RAG (this repo) | implemented | — |
| Property-graph schema | in memory, called from `retrieve` | held-out retrieval + abstention tables exist |
| Hand-checked claim path | called from `retrieve` when `HIP_ENABLE_GRAPH` and `include_graph` are true | schema note accepted |
| Graph paths vs text baseline | compared in `docs/benchmarks/graph_vs_text.md`; graph was not ahead of fused top-5 | claim path returns a supporting passage |
| Evidence-support Bayesian network | called from `ask` when `include_bayesian` and `HIP_ENABLE_BAYESIAN` are true; exact enumeration of a teaching joint; synthetic score in `docs/benchmarks/bayesian_synthetic.md` | graph can return a passage for a claim |
| Login replacing corpus field | not built | baseline honest; threat model updated |
| OTLP → Langfuse | spans exist now; collector not wired | console redaction tests green |
| pgvector adapter | not built | `VectorIndex` port stable |
| Fine-tuning / agents / cloud compare | separate projects | out of this repository — fine-tuning lives in `../finetune_model_lab` |

## Will not enter this repo

Patient data, employer data, SNOMED CT content before a licence check, or any claim of clinical validation.
