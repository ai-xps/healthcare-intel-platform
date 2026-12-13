# ADR 0009 — Hand-verified claim paths beside the text baseline

## Decision

Return typed claim paths from `retrieve` when `HIP_ENABLE_GRAPH` and `include_graph` are both true. Keep reciprocal rank fusion on the lexical list and the vector list only. Bayesian inference, the API key, and Neo4j export are specified separately in ADR 0010. They do not enter the fusion score.

## Why

ADR 0007 held the graph back until text RAG was a measured baseline. That baseline exists. The response graph is the hand-verified claim walk: concept, claim, supporting passage. Keyword mention edges stay in the store for error analysis. They are not returned. A graph count is not on the same scale as `1/(60+rank)` and is not a probability.

## Status

Accepted. ADR 0007 remains the record of the text-first decision. This ADR supersedes only the "do not return graph paths" part of that decision.
