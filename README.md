# Healthcare Intelligence Platform


Portfolio context: see the [AI-XPS Portfolio Capability Map](https://github.com/ai-xps/ai-engineering-bridge/blob/main/PORTFOLIO_CAPABILITY_MAP.md) for this repository's role, related engineering capabilities, reviewer evidence and current claim boundaries.

Expert Health Systems: this repository supplies evidence retrieval for the synthetic ACS teaching slice. See [docs/expert-health-systems/README.md](docs/expert-health-systems/README.md).

Teaching RAG service for **synthetic** healthcare guidance and ordinary enterprise policy documents.

**Not clinically validated. Do not use for patient care.** See [SAFETY.md](SAFETY.md).

Data is public or synthetic only. This is **not** a production agent, **not** a bank system, and **not** the NHS system.

Full system guide: [docs/SYSTEM.md](docs/SYSTEM.md).

**Reviewing this project?** Start with the [10-minute portfolio review](docs/PORTFOLIO_REVIEW.md) for the architecture, reproducible setup, demo, benchmark snapshot, limitations and next engineering steps.

Public target: `https://github.com/ai-xps/healthcare-intel-platform`

## What it does

1. Ingests short fictional markdown documents.
2. Chunks them by heading (about 160 words, 40-word overlap).
3. Retrieves with BM25 + vectors, fused by reciprocal rank fusion (`k=60`).
4. Optionally reranks the top candidates.
5. Answers with an extractive quote by default, or an OpenAI-compatible writer if configured.
6. Abstains on clinical demo-gate hits and weak support.
7. Returns citations and explicit non-clinical safety flags on every response.
8. Exposes `POST /retrieve` for citation-only consumers. That route does not generate an answer and does not apply the `/ask` weak-support floors.
9. Stages one governed claim beside `/ask`: require a source span, stop for a human yes/no, and store the trace. A claim with no source span is refused and that refusal is stored.
10. Exposes one read-only tool (`read_claim_trace`) with a typed schema and a log. MCP familiarity only — not a tool platform.
11. Can be deployed once on AWS App Runner. Local JSONL traces do not survive a task replacement. See [docs/deploy/aws-once.md](docs/deploy/aws-once.md).

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
bash scripts/demo.sh
uvicorn hip.api:app --reload
```

Open `http://127.0.0.1:8000/` for the demo page.

Default embedder is `hash` (deterministic, no model download). For real embeddings after locking models:

```bash
pip install -e ".[dev,embeddings]"
python scripts/lock_models.py
export HIP_EMBEDDER=bge
```

## Docker

```bash
docker compose up --build
```

API: `http://localhost:8000` · Qdrant: `http://localhost:6333`

Neo4j is off that path. `docker compose --profile graph up` starts a local Neo4j. The API copies the memory graph only when `HIP_NEO4J_URI` and `HIP_NEO4J_PASSWORD` are both set. `ask` still reads the in-memory graph.

## Evaluation

Labels are source spans in `eval/dev.jsonl` and `eval/heldout.jsonl` (not hand-picked chunk ids).

```bash
python scripts/run_eval.py
```

Writes `docs/benchmarks/baseline.md` and `eval/ragas_ready.jsonl`. Ragas is **not** the headline metric.

Hand-verified claim paths are recorded beside that baseline, not fused into it:

```bash
python scripts/run_graph_compare.py
```

See `docs/benchmarks/graph_vs_text.md`. On this teaching sample the graph passage was not ahead of fused top-5.

## Docs

- [Full system guide](docs/SYSTEM.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Growth map](docs/GROWTH.md)
- [Learning path](docs/LEARNING_PATH.md)
- [Interview notes](docs/INTERVIEW.md)
- [Threat model](docs/THREAT_MODEL.md)
- [Demo script](docs/DEMO.md)
- [One AWS deploy](docs/deploy/aws-once.md)
- [Design notes](docs/design/) (graph, Bayesian network, vocabulary)
- [Terminology vs text](docs/benchmarks/terminology_vs_text.md) — synthetic ACS projection from [clinical-term-kg](https://github.com/ai-xps/clinical-term-kg)

Sibling terminology authority: [clinical-term-kg](https://github.com/ai-xps/clinical-term-kg). Neither package imports the other; they meet through a versioned projection. A local checkout may still place that repository beside this one so the compare script can read it.

## Licence

MIT. Synthetic documents are original fictional teaching material (CC0-1.0 in front matter).

## Explainer Q&A

Fifty progressive questions for walkthroughs and interviews: [docs/EXPLAINER_QA.md](docs/EXPLAINER_QA.md).
