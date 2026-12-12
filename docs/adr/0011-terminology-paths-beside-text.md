# ADR 0011 — Terminology paths beside the text decision

## Decision

Load a schema-validated synthetic ACS projection from [clinical-term-kg](https://github.com/ai-xps/clinical-term-kg) into the in-memory graph beside the Northmere concepts. Return `TerminologyPath` objects on `RetrievalDebug` when graph retrieval is enabled. Terminology hits do not enter reciprocal rank fusion and do not choose the quoted answer.

## Why

Extends GraphRAG with terminology-aware provenance without rewriting the published text baseline. Mirrors ADR 0005 in the terminology repository.

## Status

Accepted.
