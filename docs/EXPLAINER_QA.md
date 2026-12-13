# Explainer Q&A — Healthcare Intelligence Platform

**One line:** A teaching RAG service over fictional Northmere documents: retrieve, quote or refuse, evaluate, never treat as clinical.

**How to read this:** Start at Q1. Later answers build on earlier ones. No prior knowledge of this repo is assumed. When an answer claims something exists, it names a file or folder you can open.

**Audience:** Recruiters, engineers, and curious peers who want to understand the flagship portfolio app without jargon.

**Related repositories:**

- [ai-engineering-bridge](https://github.com/ai-xps/ai-engineering-bridge) — map of Segment 1; not a second app
- [clinical-term-kg](https://github.com/ai-xps/clinical-term-kg) — synthetic ACS terminology; not imported
- [finetune-model-lab](https://github.com/ai-xps/finetune-model-lab) — trains behaviour (answer, abstain, refuse); does not import this code
- [ai-ds-learning](https://github.com/ai-xps/ai-ds-learning) — why floors are chosen on a development split and scored on held-out data

---

## Foundations (start here)

### Q1. What is this repository in plain English?

It is a teaching retrieval-augmented generation (RAG) service. You ask a question about short fictional documents. The service searches passages, then either quotes a passage or refuses. It is not a hospital system and not clinically validated. Start with [README.md](../README.md) and [SAFETY.md](../SAFETY.md).

### Q2. What problem does it try to solve?

Show that you can build a small, tested, documented AI retrieval application: ingest text, search it, answer only from retrieved text, abstain when unsafe or unsupported, and measure that behaviour with evaluation scripts.

### Q3. What is RAG here?

Split documents into passages, search those passages, then write an answer that may use only what search returned. The default writer quotes a passage. It does not invent doses, diagnoses, or policies that are not in the retrieved text. See [docs/SYSTEM.md](SYSTEM.md).

### Q4. What are the Northmere documents?

Original fiction under `data/synthetic/`. They are teaching material, not NHS guidance and not patient records. There are no dosing figures in the corpus.

### Q5. Who is this for?

You, as the builder, to practise production-shaped AI engineering. Interviewers, to see a runnable vertical slice. It is not for patients, clinicians, or real triage.

### Q6. What should someone open first?

1) [SAFETY.md](../SAFETY.md) 2) [README.md](../README.md) 3) [docs/SYSTEM.md](SYSTEM.md) 4) [docs/DEMO.md](DEMO.md). Then run `pip install -e ".[dev]" && pytest -q`.

### Q7. Where does the importable code live?

Under `src/hip/`. Tests add `src` via `pythonpath` in `pyproject.toml`, so imports look like `from hip.service import RagService`.

### Q8. What is a passage?

One chunk of a document with a stable `passage_id`. Chunking is heading-aware (~160 words, 40-word overlap) in `src/hip/chunk/chunker.py`.

### Q9. What is a corpus in this repo?

A named collection: `healthcare_guidance`, `enterprise_policy`, or `all`. The request chooses the corpus. There is no login that grants corpus access.

### Q10. How do I prove it runs?

Documented check: `pip install -e ".[dev]" && pytest -q && bash scripts/demo.sh`. CI also lives under `.github/workflows/ci.yml`.

---

## What this project does

### Q1. What happens when I call ask?

`RagService.ask` applies the safety gate, searches, may abstain, then writes a response with citations and safety flags. HTTP entry is `src/hip/api.py` calling that service.

### Q2. What is abstention?

The service returns `outcome="abstained"` and a reason, with no citations. Example: a dose question is refused before search. Floors for abstention scores are chosen on the development eval split.

### Q3. What is hybrid search?

BM25 (keywords) plus vector search, fused by reciprocal rank fusion with `k=60`. Rank fusion scores are not probabilities. See `src/hip/retrieve/hybrid.py` and `tests/test_hybrid.py`.

### Q4. What is BM25?

A keyword score: rare words that appear in the question push a matching passage up the list. Implemented with `rank_bm25.BM25Okapi` in the lexical path.

### Q5. What are embeddings here?

A list of floats standing in for text. Default `hash` embedder is deterministic for tests/CI. Optional `bge` is a real local model. Hash embeddings do not measure meaning the way BGE does.

### Q6. Does it always generate free text?

No. The default writer is extractive: it quotes a retrieved passage. An OpenAI-compatible writer is optional when configured. Citations must refer to retrieved passage ids.

### Q7. What about the knowledge graph?

Optional graph-assisted retrieval when `HIP_ENABLE_GRAPH` and `include_graph` are both true. Claim paths are fictional provenance beside the text baseline (ADR 0009). They do not replace the text decision.

### Q8. What about the Bayesian network?

A teaching evidence posterior can attach when `include_bayesian` and `HIP_ENABLE_BAYESIAN` are true. It does not change the outcome, quote, or fusion score. See ADR 0007 / 0010.

### Q9. What evaluation exists?

`eval/` holds questions, frozen floors, and reports. Scripts under `scripts/` run eval, freeze, label resolve, and demo. `eval/last_report.json` records a teaching sample with honest small-n notes.

### Q10. What ops pieces exist?

Dockerfile, docker-compose, GitHub Actions CI, tracing (`src/hip/tracing`), `.env.example`, and operator scripts. Response caching is deliberately omitted so retrieval quality stays measurable (ADR).

---

## How it works

### Q1. How should a newcomer read the code?

Order in SYSTEM.md: chunking → lexical → hybrid → safety gate → `service.ask` → evaluate → API → tracing → optional graph/bayesian. Open the test first, then the module it exercises.

### Q2. What is a Protocol in this repo?

A typing contract in `src/hip/retrieve/ports.py`. Any object with the listed methods qualifies. There is no heavy base class. Decision records for those choices live in `docs/adr/`.

### Q3. How does authentication work?

`POST /ask` depends on `verify_api_key`. When `HIP_API_KEY` is unset the check returns and the demo stays open. A set key is a shared secret, not permission to see a corpus.

### Q4. What does every AskResponse carry for safety?

`SafetyFlags()` sets `clinical_use` false, `validation` to `not_clinically_validated`, and `policy_gate` to `demo_control_not_a_safety_case`.

### Q5. How are eval labels designed?

Labels name source spans before chunk ids. `resolve_labels` turns spans into passage ids. Floors are chosen on `eval/dev.jsonl` and scored on held-out after that choice.

### Q6. What is reciprocal rank fusion?

`score = 1/(k+rank)` with `k=60` merges two ranked lists using rank, not the original score. Do not treat the fused score as a calibrated probability.

### Q7. Where are architecture decisions recorded?

`docs/adr/` (for example vector port, pluggable writer, abstention utility, graph/BN deferred). `docs/design/` holds further design notes.

### Q8. What is in docs/ besides SYSTEM?

ARCHITECTURE, DEMO, GROWTH, INTERVIEW, LEARNING_PATH, THREAT_MODEL, ADRs, benchmarks, design notes.

### Q9. How is the demo run?

`bash scripts/demo.sh` and [docs/DEMO.md](DEMO.md). There is also `demo/index.html` for a simple front face.

### Q10. What Python version is required?

`requires-python >=3.12` in `pyproject.toml`. CI installs Python 3.12.

---

## Quality, safety, and limits

### Q1. Is this clinically validated?

No. Every safety surface says so. Do not use outputs for patient care, prescribing, diagnosis, or triage.

### Q2. What tests exist?

Multiple modules under `tests/` (API, chunking, hybrid, lexical, graph paths, bayesian, tracing, system guide). Collecting tests should report dozens of cases on a healthy checkout.

### Q3. How do you talk about failure honestly?

Evaluation notes wide Wilson intervals on small teaching samples. Injection tokens must not leak. Over-refusal and harmful-answer counts are tracked in reports.

### Q4. What is deliberately not built?

Examples: production clinical safety case; response cache (so quality stays measurable); claiming the graph path is clinical evidence.

### Q5. How does this differ from fine-tuning?

This repo swaps writers and re-ingests documents when facts change. Fine-tuning changes weights. Behaviour training for answer, abstain, and refuse lives in [finetune-model-lab](https://github.com/ai-xps/finetune-model-lab), which does not import this package.

### Q6. What threat thinking exists?

[docs/THREAT_MODEL.md](THREAT_MODEL.md) and safety gate behaviour. Prompt injection handling is part of evaluation expectations.

### Q7. Can someone fork this for another city or domain?

Yes as a teaching pattern: replace synthetic corpus, keep abstention and citation rules, re-run eval. Do not claim clinical validation after a fork either.

### Q8. What evidence should I point to in an interview?

Runnable app + tests + CI + SYSTEM.md + last_report.json + ADRs. Prefer those over slides.

### Q9. What are known limitations of the default embedder?

Hash embeddings are for determinism in CI. They are not a claim about semantic quality. Use BGE locally when you need real vectors.

### Q10. Where is the public GitHub target?

`https://github.com/ai-xps/healthcare-intel-platform`.

---

## How it connects to other work

### Q1. How does the AI Engineering Bridge relate?

[ai-engineering-bridge](https://github.com/ai-xps/ai-engineering-bridge) is the map of Segment 1. It points here for code. It is not a second application.

### Q2. How does ai-ds-learning relate?

[ai-ds-learning](https://github.com/ai-xps/ai-ds-learning) encodes why floors are chosen on a development split and then scored on held-out data. Concepts stay there. This repo holds the runnable evaluation.

### Q3. Where do ports and decision records live?

In this repo: `src/hip/retrieve/ports.py` and `docs/adr/`.

### Q4. How does finetune-model-lab relate?

[finetune-model-lab](https://github.com/ai-xps/finetune-model-lab) trains policy behaviour (ANSWER / ABSTAIN / REFUSE) on synthetic Northmere staff questions. It does not import `hip`. Retrieval here keeps the facts.

### Q5. How does clinical-term-kg relate?

[clinical-term-kg](https://github.com/ai-xps/clinical-term-kg) is the synthetic terminology authority for Segment 1. It ships a schema-validated projection. This platform loads `TerminologyPath` beside claim paths without importing the `ctkg` package. No SNOMED CT content. Axioms are not probabilities.

### Q6. Is this a disposition or diagnosis system?

No. This is a teaching retrieval service over fictional documents. It does not decide what happens next for a patient, and it is not for patient care.

### Q7. Are unrelated notebooks an input?

No. The public siblings are the bridge, the terminology authority, the fine-tune lab, and the evaluation vault.

### Q8. Is this connected to any other product?

No.

### Q9. Where is progress tracked outside git?

In [ai-engineering-bridge](https://github.com/ai-xps/ai-engineering-bridge). Prefer this repository's evidence when a note and a commit disagree.

### Q10. What is Segment 2 after this?

The governed claim beside `/ask` is in this repository (ADR 0012): a human yes/no, a stored refusal when the source span is missing, and one read-only trace tool. It is not a second platform, and it is not for patient care. See [ai-engineering-bridge](https://github.com/ai-xps/ai-engineering-bridge).

---

*Generated for interview and walkthrough use. Prefer repo evidence over memory. Update answers when the code changes.*
