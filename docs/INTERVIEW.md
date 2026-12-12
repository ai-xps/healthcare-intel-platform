# Interview notes

Each answer ends with evidence status.

## RAG versus fine-tuning

RAG looks up passages when the corpus changes; fine-tuning changes model weights. This repo swaps writers and re-ingests documents. No training run exists here.  
**shown in this repo**: ingest + retrieve + extractive writer.  
**built in sibling**: [finetune-model-lab](https://github.com/ai-xps/finetune-model-lab) — policy LoRA/QLoRA (behaviour, not facts); see that repo’s `docs/INTERVIEW.md` and `docs/benchmarks/baseline_vs_tuned.md`.

## Hybrid search

BM25 and vectors fail differently. RRF with `k=60` merges ranks after corpus filtering.  
**shown in this repo**: `src/hip/retrieve/hybrid.py`, `tests/test_hybrid.py`.

## Reranking

Cross-encoder scores question–passage pairs for the top fused candidates only. Default off in CI.  
**shown in this repo**: `src/hip/retrieve/rerank.py` (optional path).

## Chunking

Heading-aware packing (~160 words, 40-word overlap), stable passage ids.  
**shown in this repo**: `src/hip/chunk/chunker.py`.

## Evaluation

Span labels before chunk ids; floors on dev only; held-out scored once; Wilson intervals; abstention table. Small-n honesty in the benchmark preface.  
**shown in this repo**: `src/hip/evaluate/runner.py`, `eval/`.

## Hallucinations

Extractive default quotes retrieved text. Citation ids must be retrieved. Injection token must not appear.  
**shown in this repo**: writers + tests.

## Caching

Omitted on purpose so retrieval quality stays measurable.  
**shown in this repo** as an ADR decision.

## Concurrency

FastAPI without a global lock; indexes read-only after ingest.  
**shown in this repo**: `src/hip/service.py`, `src/hip/api.py`.

## Security

Threat model, demo gate, filter-before-fusion, redacting traces, secret scan in CI.  
**shown in this repo**: `docs/THREAT_MODEL.md`.

## Observability

Spans `hip.retrieve` / `hip.generate` with allow-listed attributes. Langfuse collector later.  
**shown in this repo**: `src/hip/tracing/otel.py`. Claim paths are on `retrieve`. The evidence posterior is opt-in on `ask` and is not a clinical score.
