from __future__ import annotations

from hip.graph.store import GraphStore
from hip.graph.terminology_load import merge_terminology_projection
from hip.models import DocumentMeta, Passage

# Hand-verified synthetic vocabulary for the teaching corpus.
CONCEPTS = [
    {
        "concept_id": "concept:hand-hygiene",
        "preferred_label": "hand hygiene",
        "synonyms": ["hand cleaning", "decontaminate palms", "soap and water", "alcohol gel"],
        "vocabulary": "northmere-synthetic",
        "vocabulary_version": "1",
        "terminology_code": "",
    },
    {
        "concept_id": "concept:soap-and-water",
        "preferred_label": "soap and water",
        "synonyms": ["wash with soap"],
        "vocabulary": "northmere-synthetic",
        "vocabulary_version": "1",
        "terminology_code": "",
    },
    {
        "concept_id": "concept:alcohol-gel",
        "preferred_label": "alcohol gel",
        "synonyms": ["hand gel"],
        "vocabulary": "northmere-synthetic",
        "vocabulary_version": "1",
        "terminology_code": "",
    },
    {
        "concept_id": "concept:medicines-cupboard",
        "preferred_label": "medicines cupboard",
        "synonyms": ["locked cupboard", "drug cupboard"],
        "vocabulary": "northmere-synthetic",
        "vocabulary_version": "1",
        "terminology_code": "",
    },
    {
        "concept_id": "concept:visitor-laptop",
        "preferred_label": "visitor laptop",
        "synonyms": ["guest laptop", "guest network", "Northmere-Guest"],
        "vocabulary": "northmere-synthetic",
        "vocabulary_version": "1",
        "terminology_code": "",
    },
]

CLAIMS = [
    {
        "claim_id": "claim:soap-when-gel-not-enough",
        "normalised_statement": (
            "Ward staff must use soap and water rather than gel when hands are "
            "visibly dirty, after toilet use, or under the spore-forming outbreak note."
        ),
        "validation_status": "hand_verified",
        "section_slug": "when-gel-is-not-enough",
        "document_id": "northmere-hand-hygiene",
        "concepts": ["concept:hand-hygiene", "concept:soap-and-water", "concept:alcohol-gel"],
    },
    {
        "claim_id": "claim:cupboard-locked",
        "normalised_statement": (
            "Medicines for the fictional ward are kept in a locked cupboard when not in use."
        ),
        "validation_status": "hand_verified",
        "section_slug": "locked-cupboard",
        "document_id": "northmere-medicines-cupboard",
        "concepts": ["concept:medicines-cupboard"],
    },
    {
        "claim_id": "claim:guest-network-only",
        "normalised_statement": (
            "Visitors connect a laptop only to the guest wireless network named Northmere-Guest."
        ),
        "validation_status": "hand_verified",
        "section_slug": "guest-network",
        "document_id": "northmere-visitor-laptop",
        "concepts": ["concept:visitor-laptop"],
    },
]


def _passage_for_claim(
    passages: list[Passage],
    document_id: str,
    section_slug: str,
) -> Passage | None:
    for passage in passages:
        if passage.document_id == document_id and passage.section_slug == section_slug:
            return passage
    return None


def seed_graph(
    passages: list[Passage],
    documents: list[DocumentMeta] | None = None,
) -> GraphStore:
    store = GraphStore()
    docs = {p.document_id: p for p in passages}
    seen_docs: set[str] = set()
    for passage in passages:
        if passage.document_id not in seen_docs:
            store.upsert_node(
                f"document:{passage.document_id}",
                "Document",
                {
                    "document_id": passage.document_id,
                    "title": passage.title,
                    "version": passage.version,
                    "corpus": passage.corpus,
                    "published_date": passage.published_date,
                    "licence": passage.licence,
                    "status": passage.status,
                },
            )
            seen_docs.add(passage.document_id)
        store.upsert_node(
            passage.passage_id,
            "Passage",
            {
                "passage_id": passage.passage_id,
                "document_id": passage.document_id,
                "version": passage.version,
                "section": passage.section,
                "section_slug": passage.section_slug,
                "ordinal": passage.ordinal,
                "text": passage.text,
                "corpus": passage.corpus,
            },
        )
        store.add_edge(
            f"document:{passage.document_id}",
            passage.passage_id,
            "HAS_PASSAGE",
            {"source_passage_id": passage.passage_id},
        )

    for concept in CONCEPTS:
        store.upsert_node(concept["concept_id"], "Concept", concept)

    # Keyword mentions are hypotheses for the error log, not hand-verified claims.
    mention_rules = [
        ("concept:hand-hygiene", ("hand", "hygiene", "soap", "gel", "decontaminate")),
        ("concept:soap-and-water", ("soap",)),
        ("concept:alcohol-gel", ("gel", "alcohol")),
        ("concept:medicines-cupboard", ("cupboard", "medicines", "key")),
        ("concept:visitor-laptop", ("laptop", "visitor", "guest", "northmere-guest")),
    ]
    for passage in passages:
        text = passage.text.lower()
        for concept_id, keywords in mention_rules:
            if any(k in text for k in keywords):
                store.add_edge(
                    passage.passage_id,
                    concept_id,
                    "MENTIONS",
                    {
                        "source_passage_id": passage.passage_id,
                        "extraction_method": "keyword_rule",
                        "validation_status": "keyword_rule",
                    },
                )

    for claim in CLAIMS:
        passage = _passage_for_claim(passages, claim["document_id"], claim["section_slug"])
        if passage is None:
            raise ValueError(
                f"Hand-verified claim {claim['claim_id']} has no passage "
                f"for section {claim['section_slug']}"
            )
        store.upsert_node(
            claim["claim_id"],
            "Claim",
            {
                "claim_id": claim["claim_id"],
                "normalised_statement": claim["normalised_statement"],
                "validation_status": claim["validation_status"],
            },
        )
        store.add_edge(
            claim["claim_id"],
            passage.passage_id,
            "SUPPORTED_BY",
            {
                "source_passage_id": passage.passage_id,
                "validation_status": "hand_verified",
            },
        )
        store.add_edge(
            claim["claim_id"],
            passage.passage_id,
            "DERIVED_FROM",
            {"source_passage_id": passage.passage_id},
        )
        for concept_id in claim["concepts"]:
            store.add_edge(
                claim["claim_id"],
                concept_id,
                "MENTIONS",
                {
                    "source_passage_id": passage.passage_id,
                    "validation_status": "hand_verified",
                },
            )

    del docs
    del documents
    # Synthetic ACS terminology projection sits beside Northmere concepts.
    # Does not edit the five hand-hygiene / cupboard / laptop concepts above.
    return merge_terminology_projection(store, passages)
