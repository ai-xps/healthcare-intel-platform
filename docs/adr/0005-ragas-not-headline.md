# ADR 0005 — Ragas is not the headline

## Decision

Export `eval/ragas_ready.jsonl` for optional later use. Headline metrics are deterministic (Precision/Recall/MRR/nDCG, abstention table, citation precision, injection leaks).

## Why

An LLM judge on a 10-question sample adds a second moving model and can reward fluent wrong answers.

## Status

Accepted.
