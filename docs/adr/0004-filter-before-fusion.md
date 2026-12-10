# ADR 0004 — Filter before fusion

## Decision

Apply `allowed_document_ids` inside lexical and vector search before RRF.

## Why

A forbidden passage must never receive rank points. Filtering after fusion can still let a cross-corpus distractor win intermediate ranking and confuse debugging.

## Status

Accepted.
