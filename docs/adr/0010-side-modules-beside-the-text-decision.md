# ADR 0010 — Side modules beside the text decision

## Decision

Link the modules that already had code, without letting them change the text answer.

1. When `include_bayesian` and `HIP_ENABLE_BAYESIAN` are both true, `ask` attaches an `EvidenceSupport` posterior. The default request leaves it off. The clinical demo gate still returns before retrieval and before the network, so a refused dose question has no posterior. The posterior does not choose abstention, the quote, or the fusion score. Inference enumerates one documented joint (`enumerated_joint_v1`). `pgmpy` is not a dependency. Sensitivity checks live in tests and `scripts/run_bayesian_eval.py`. They are not attached to the answer.
2. `POST /ask` depends on `verify_api_key`. If `HIP_API_KEY` is unset, the check returns and the local demo stays open. If it is set, a missing or wrong `X-API-Key` is HTTP 401. This is a shared secret, not a login, and it does not authorise a corpus.
3. `ingest` calls `export_to_neo4j` only when `HIP_NEO4J_URI` and `HIP_NEO4J_PASSWORD` are both set. Failure is recorded on the service, the password is removed from that record, and the in-memory graph remains the store `ask` reads. Compose starts Neo4j only with the `graph` profile. The default compose file does not point the API at it.
4. `ingest` builds a DocumentReference-shaped catalogue with no Patient subject. `GET /documents` returns it. `ask` does not.
5. Retrieval results stay uncached. ADR 0008 stands.

## Why

The graph entry ticket for the evidence network is met, and the API-key and Neo4j functions were already written. Leaving them uncalled made the build look unfinished. A posterior on every answer would look like a clinical confidence score, so the request must ask for it. A configured export must not take the teaching API down.

## Status

Accepted. This supersedes the sentence in ADR 0009 that left Bayesian inference, API-key enforcement, and Neo4j off every path. Neo4j stays off the ask path. ADR 0007 remains the record of the text-first decision.
