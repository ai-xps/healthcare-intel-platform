# Graph schema (design only — not implemented)

Entry ticket: the held-out retrieval table and the abstention table exist in `docs/benchmarks/baseline.md`.

## Purpose

Represent concepts, claims, and provenance explicitly so a later GraphRAG step can answer “what is related, through which relation, and which passage supports it?” Text RAG remains the comparison baseline.

## Node types

| Node | Fields |
| --- | --- |
| Document | document_id, title, publisher, published_date, version, licence, corpus, status |
| Passage | passage_id, document_id, version, section, text, ordinal |
| Concept | concept_id, preferred_label, synonyms, vocabulary, vocabulary_version, terminology_code (empty until licensed) |
| Entity | entity_id, normalised_label, type |
| Qualifier | qualifier_id, kind (negation, temporality, severity, certainty), value |
| Claim | claim_id, normalised_statement, validation_status |

## Relationship types

- `HAS_PASSAGE`: Document → Passage
- `MENTIONS`: Passage → Concept or Entity
- `SUPPORTED_BY`: Claim → Passage
- `DERIVED_FROM`: extracted element → Passage
- `SAME_AS`: Concept → Concept (mapping provenance required)
- `HAS_QUALIFIER`: Claim → Qualifier

No `CAUSES` edge in this design. Causal language needs a separate justification.

## Store choice (later)

One property graph: Neo4j Community in Docker. RDF/OWL remain an interoperability learning strand, not a second production store.

## Provenance rule

Every future fact points at a passage id produced by this text-RAG release. Unsupported edges are rejected; the original passage is kept.
