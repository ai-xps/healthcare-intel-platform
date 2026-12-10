# Growth map

Text RAG in this release is the permanent baseline. Later stages must beat it on the same labelled questions.

| Stage | Status | Entry ticket |
| --- | --- | --- |
| Text RAG (this repo) | implemented | — |
| Property-graph schema | design in `docs/design/graph_schema.md` | held-out retrieval + abstention tables exist |
| Hand-checked graph + one multi-hop query | not built | schema note accepted; Neo4j in Docker |
| Graph-guided retrieval vs text baseline | not built | graph returns a supporting passage for a claim |
| Evidence-support Bayesian network (`pgmpy`) | design in `docs/design/bayesian_network.md` | graph can return a passage for a claim |
| Login replacing corpus field | not built | baseline honest; threat model updated |
| OTLP → Langfuse | spans exist now; collector not wired | console redaction tests green |
| pgvector adapter | not built | `VectorIndex` port stable |
| Fine-tuning / agents / cloud compare | separate projects | out of this repository |

## Will not enter this repo

Patient data, employer data, SNOMED CT content before a licence check, or any claim of clinical validation.
