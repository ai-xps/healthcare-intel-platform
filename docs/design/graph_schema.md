# Graph schema

The in-memory store is seeded at ingest and read by `retrieve`. `export_to_neo4j` runs only when `HIP_NEO4J_URI` and `HIP_NEO4J_PASSWORD` are both set. `ask` does not read Neo4j. Default Compose does not start it.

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
- `SAME_AS`: not in the seed. A false hand-hygiene to soap-and-water edge was removed. A true identity link needs a real passage and a real synonym pair.
- `HAS_QUALIFIER`: Claim → Qualifier

No `CAUSES` edge in this design. Causal language needs a separate justification.

## Synthetic ACS projection

`seed_graph` calls `merge_terminology_projection` after the Northmere seed. Concepts use vocabulary `synthetic-acs`. Accepted mappings are `Mapping` nodes. Leaf findings/observables without typed edges cite the ACS overview passage. Retrieval returns `terminology_paths` beside claim paths; fusion is unchanged (ADR 0011).

## Store choice (later)

One property graph: Neo4j Community in Docker. RDF/OWL remain an interoperability learning strand, not a second production store. [clinical-term-kg](https://github.com/ai-xps/clinical-term-kg) holds the RDF/OWL release. A local checkout still uses the directory name `clinical_term_KG`.

## Provenance rule

Every future fact points at a passage id produced by this text-RAG release. Unsupported edges are rejected; the original passage is kept.
