# ADR 0002 — Pluggable writer

## Decision

Default writer is extractive (no API key). Optional OpenAI-compatible writer when `HIP_LLM_BASE_URL` is set.

## Why

CI and demos stay deterministic. Generation quality is separable from retrieval quality.

## Status

Accepted.
