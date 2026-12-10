# Healthcare Intelligence Platform

Teaching RAG service for **synthetic** healthcare guidance and ordinary enterprise policy documents.

**Not clinically validated. Do not use for patient care.** See [SAFETY.md](SAFETY.md).

Public target: `https://github.com/ai-xps/healthcare-intel-platform`

## What it does

1. Ingests short fictional markdown documents.
2. Chunks them by heading (about 160 words, 40-word overlap).
3. Retrieves with BM25 + vectors, fused by reciprocal rank fusion (`k=60`).
4. Optionally reranks the top candidates.
5. Answers with an extractive quote by default, or an OpenAI-compatible writer if configured.
6. Abstains on clinical demo-gate hits and weak support.
7. Returns citations and explicit non-clinical safety flags on every response.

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

## Evaluation

Labels are source spans in `eval/dev.jsonl` and `eval/heldout.jsonl` (not hand-picked chunk ids).

```bash
python scripts/run_eval.py
```

Writes `docs/benchmarks/baseline.md` and `eval/ragas_ready.jsonl`. Ragas is **not** the headline metric.

## Docs

- [Architecture](docs/ARCHITECTURE.md)
- [Growth map](docs/GROWTH.md)
- [Learning path](docs/LEARNING_PATH.md)
- [Interview notes](docs/INTERVIEW.md)
- [Threat model](docs/THREAT_MODEL.md)
- [Demo script](docs/DEMO.md)
- [Design notes](docs/design/) (graph, Bayesian network, vocabulary)

## Licence

MIT. Synthetic documents are original fictional teaching material (CC0-1.0 in front matter).
