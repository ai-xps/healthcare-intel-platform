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
| Terminology projection (synthetic ACS) | loaded beside claim paths | schema-validated file from [clinical-term-kg](https://github.com/ai-xps/clinical-term-kg); see `docs/benchmarks/terminology_vs_text.md` |
| Governed claim + human stop | implemented beside `/ask` | source-span refusal stored; human yes required; see ADR 0012 |
| One read-only MCP-shaped tool | `read_claim_trace` on `POST /mcp` | schema + log; not a tool platform |
| One AWS App Runner deploy | runbook in `docs/deploy/aws-once.md` | health check, secret outside repo, latency, cost, rollback |
| Fine-tuning / second cloud / tool platform | separate or parked | fine-tuning lives in [finetune-model-lab](https://github.com/ai-xps/finetune-model-lab); GCP and certificates wait |
| Classical ML lifecycle | specification only, outside this repo | [predictivemodelling-mlops](https://github.com/ai-xps/predictivemodelling-mlops), not started |

## Will not enter this repo

Patient data, employer data, SNOMED CT content before a licence check, or any claim of clinical validation. Synthetic ACS content from [clinical-term-kg](https://github.com/ai-xps/clinical-term-kg) is allowed only as a schema-validated projection with `clinical_use: false`. This service is not a production agent, not a bank system, and not the NHS system.
