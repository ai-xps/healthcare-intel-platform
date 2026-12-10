# ADR 0001 — VectorIndex port

## Decision

Talk to vectors through `VectorIndex` (`upsert`, `search` with `allowed_document_ids`). Ship in-memory + Qdrant adapters.

## Why

Keeps tests free of Docker and allows a later pgvector adapter without rewriting retrieval tests.

## Status

Accepted.
