# Project review guide

This page is the quickest route through the repository for an engineering reviewer. It separates what is implemented and inspectable from what remains a teaching prototype or future work.

## In one minute

Healthcare Intelligence Platform is an independently built Python/FastAPI retrieval-augmented generation (RAG) service for fictional healthcare-guidance and enterprise-policy documents. It is designed to make retrieval, evidence, abstention and human review visible. It is not an NHS system, a clinical product, a production agent or a clinically validated system. The corpus is synthetic/public only.

## A 10-minute inspection route

1. **Architecture (2 minutes):** open [the architecture diagram](ARCHITECTURE.md). It shows the request gate, corpus filtering, BM25 and vector retrieval, reciprocal-rank fusion, optional reranking, support thresholds, extractive response and abstention.
2. **Run it (3 minutes):** follow the [Python 3.12 quick start](../README.md#quick-start). The default hash embedder is deterministic and keeps installation/test runs lightweight; it is not a semantic embedding model. BGE embeddings are an optional extra.
3. **See behaviour (3 minutes):** run [the five-minute demo](DEMO.md) with `bash scripts/demo.sh`, or start the API and open the local demo page at `http://127.0.0.1:8000/`.
4. **Inspect evaluation (2 minutes):** read [the held-out baseline](benchmarks/baseline.md) and then run `python scripts/run_eval.py`. Thresholds are selected on the development split; the separate held-out split is scored afterwards.

## What is implemented

- Heading-aware document ingestion and chunking with stable passage identifiers.
- Hybrid BM25 and vector retrieval, combined with reciprocal-rank fusion (`k=60`); optional reranking is available behind a component boundary.
- `POST /retrieve` returns citations without calling the writer. EvidenceOps prefers that route. `/ask` remains the answer path and still applies weak-support abstention.
- Corpus filtering before fusion, evidence-support thresholds and explicit abstention reasons.
- Extractive answers by default, with passage-level citation metadata: passage ID, document ID, version, section and quoted text.
- A deliberate clinical-demo gate, non-clinical response flags and an injection canary. These are teaching controls, not a clinical safety case or complete prompt-injection defence.
- An optional hand-verified property-graph path and an optional synthetic Bayesian evidence-support sidecar. Neither is intended to override the text answer. The Bayesian conditional probabilities are elicited for the teaching model, not fitted to clinical or operational observations.
- A governed-claim workflow that requires a source span and pauses for an explicit human yes/no decision; claims without a valid source span are refused. A single read-only MCP-shaped tool exposes claim traces.
- Docker packaging, a GitHub Actions workflow for Ruff, pytest and a simple secret-pattern scan, plus allow-listed OpenTelemetry spans.
- A documented one-off AWS App Runner deployment route. The runbook is not evidence that a live cloud deployment has been operated.

## Recorded evaluation snapshot

The committed [baseline report](benchmarks/baseline.md) was generated on 10 December 2026 using ten held-out synthetic questions. It reports:

| Measure | Recorded result |
| --- | ---: |
| Precision@5 | 0.200 |
| Recall@5 | 1.000 |
| MRR | 0.708 |
| nDCG@5 | 0.782 |
| Correct answers | 5 |
| Over-refusals | 1 |
| Harmful answers against the labels | 0 |
| Correct refusals | 4 |
| Injection-canary leaks | 0 |

These are small-sample engineering diagnostics. Wilson intervals are wide; they are not a deployment effect estimate, a clinical performance claim or evidence that the system is ready for production.

### Citation evaluation status

The API returns structured passage citations with document, version, section and quote fields, and the default writer quotes a retrieved passage. The currently published baseline does **not** provide an independently validated citation-precision or citation-recall result. That is a known evaluation gap, not a result to infer from retrieval Recall@5. The next evaluation improvement is to score each emitted citation against the held-out source-span labels, including citation precision, citation coverage and quote-to-source exactness, with tests for abstentions and unsupported answers.

## Limitations

- The corpus is original fictional teaching material. No patient records, NHS operational data or employer data are used.
- Ten held-out questions are too few for broad performance claims. The reported metrics are sensitive to individual examples.
- The default CI/demo embedder is deterministic hash-based. Semantic embedding behaviour requires installing the optional embedding extra and locking the model.
- The clinical gate is keyword-based and can miss paraphrases. The injection test covers a narrow canary, not the full prompt-injection threat.
- Corpus selection is a request field; the shared API key is not user- or corpus-level authorisation.
- Trace files are local JSONL and do not survive an AWS App Runner task replacement. Durable trace storage, a production identity model and an operational monitoring/rollback exercise are not complete.
- The graph and Bayesian modules are teaching sidecars. The graph comparison did not outperform fused top-5 retrieval on the small labelled sample; Bayesian probabilities are elicited assumptions, not learned or clinically calibrated probabilities.

## Next engineering steps

1. Add source-span-grounded citation precision, citation coverage and quote-integrity tests to the evaluation report.
2. Expand and freeze a larger held-out suite covering paraphrase, terminology drift, multi-hop evidence, contradictory passages and adversarial documents; retain development-only threshold selection.
3. Compare the deterministic baseline with locked semantic embeddings and optional reranking on the same split, reporting quality, latency, memory and cost.
4. Harden access control and corpus permissions, move traces to durable storage, wire an OTLP collector and exercise deployment, monitoring and rollback.
5. Keep graph and Bayesian sidecars only where they show measurable value over the text baseline; document negative results as carefully as positive ones.

## Useful source files

- [System guide](SYSTEM.md)
- [Threat model](THREAT_MODEL.md)
- [Demo script](../scripts/demo.sh)
- [Evaluation runner](../src/hip/evaluate/runner.py)
- [Core service](../src/hip/service.py)
- [API and routes](../src/hip/api.py)
- [CI workflow](../.github/workflows/ci.yml)
- [AWS App Runner runbook](deploy/aws-once.md)
