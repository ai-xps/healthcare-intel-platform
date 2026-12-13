from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from hip.graph.store import GraphStore
from hip.models import Passage

DEFAULT_PROJECTION = (
    Path(__file__).resolve().parents[3]
    / "data"
    / "terminology"
    / "synthetic-acs-2026.12.1.json"
)
DEFAULT_SCHEMA = (
    Path(__file__).resolve().parents[3]
    / "data"
    / "terminology"
    / "hip_projection.schema.json"
)

# Teaching default when a concept has no typed relationship provenance.
DEFAULT_PASSAGE_TOKEN = "passage:northmere-acs-chest-pain#acs-overview"


def _resolve_passage_id(token: str, passages: list[Passage]) -> str | None:
    """Map projection provenance tokens to HIP passage ids.

    Projection form: passage:{document_id}#{section_slug}
    HIP form: {document_id}:{version}:{section_slug}:{ordinal}
    """
    if not token:
        return None
    if any(p.passage_id == token for p in passages):
        return token
    if token.startswith("passage:") and "#" in token:
        body = token.removeprefix("passage:")
        document_id, section_slug = body.split("#", 1)
        for passage in passages:
            if passage.document_id == document_id and passage.section_slug == section_slug:
                return passage.passage_id
    return None


def load_projection(path: Path | None = None) -> dict[str, Any]:
    projection_path = path or DEFAULT_PROJECTION
    if not projection_path.exists():
        return {}
    data = json.loads(projection_path.read_text(encoding="utf-8"))
    schema_path = DEFAULT_SCHEMA
    if schema_path.exists():
        try:
            import jsonschema

            schema = json.loads(schema_path.read_text(encoding="utf-8"))
            jsonschema.validate(instance=data, schema=schema)
        except ImportError:
            pass
    if data.get("safety", {}).get("clinical_use") is not False:
        raise ValueError("terminology projection must set clinical_use false")
    return data


def _has_terminology_mention(store: GraphStore, concept_id: str) -> bool:
    for edge, src in store.neighbors(concept_id, rel_types={"MENTIONS"}, direction="in"):
        if src.get("label") != "Passage":
            continue
        if (edge.get("properties") or {}).get("extraction_method") == "terminology_projection":
            return True
    return False


def merge_terminology_projection(
    store: GraphStore,
    passages: list[Passage],
    projection: dict[str, Any] | None = None,
) -> GraphStore:
    """Load synthetic ACS concepts beside Northmere concepts. Does not edit Northmere seeds."""
    data = projection if projection is not None else load_projection()
    if not data:
        return store

    release_id = data.get("release", {}).get("release_id", "")
    code_to_node: dict[str, str] = {}
    default_passage_id = _resolve_passage_id(DEFAULT_PASSAGE_TOKEN, passages)

    for concept in data.get("concepts", []):
        node_id = concept["concept_id"]
        if node_id in store.nodes:
            continue
        props = {
            "concept_id": node_id,
            "preferred_label": concept["preferred_label"],
            "synonyms": concept.get("synonyms") or [],
            "vocabulary": concept.get("vocabulary", "synthetic-acs"),
            "vocabulary_version": concept.get("vocabulary_version", ""),
            "terminology_code": concept.get("terminology_code", ""),
            "active": concept.get("active", True),
            "definition_status": concept.get("definition_status"),
            "local_code": concept.get("local_code"),
            "iri": concept.get("iri"),
            "release_id": release_id,
        }
        store.upsert_node(node_id, "Concept", props)
        if concept.get("local_code"):
            code_to_node[concept["local_code"]] = node_id

    for rel in data.get("relationships", []):
        if not rel.get("active", True):
            continue
        passage_token = rel.get("source_passage_id", "")
        passage_id = _resolve_passage_id(passage_token, passages)
        if passage_id is None:
            continue
        source = code_to_node.get(rel["source_id"], rel["source_id"])
        destination = code_to_node.get(rel["destination_id"], rel["destination_id"])
        if source not in store.nodes or destination not in store.nodes:
            continue
        store.add_edge(
            source,
            destination,
            rel["type"],
            {
                "source_passage_id": passage_id,
                "validation_status": rel.get("validation_status", "hand_verified"),
                "relationship_group": rel.get("relationship_group", 0),
                "characteristic_type": rel.get("characteristic_type", "stated"),
                "release_id": release_id,
                "relationship_id": rel.get("relationship_id"),
            },
        )
        if passage_id in store.nodes:
            store.add_edge(
                passage_id,
                source,
                "MENTIONS",
                {
                    "source_passage_id": passage_id,
                    "validation_status": "hand_verified",
                    "extraction_method": "terminology_projection",
                    "release_id": release_id,
                },
            )

    # Accepted mappings become first-class nodes so pathway codes can retrieve.
    for mapping in data.get("mappings", []):
        if not mapping.get("active", True):
            continue
        if mapping.get("state") != "accepted":
            continue
        concept_node = code_to_node.get(mapping["concept_id"])
        if concept_node is None or concept_node not in store.nodes:
            continue
        mapping_id = f"mapping:{mapping['mapping_id']}"
        store.upsert_node(
            mapping_id,
            "Mapping",
            {
                "mapping_id": mapping["mapping_id"],
                "pathway_code": mapping["pathway_code"],
                "concept_id": concept_node,
                "local_code": mapping["concept_id"],
                "state": mapping["state"],
                "reviewer_confidence": mapping.get("reviewer_confidence"),
                "release_id": release_id,
            },
        )
        store.add_edge(
            mapping_id,
            concept_node,
            "MAPS_TO",
            {
                "validation_status": "hand_verified",
                "release_id": release_id,
                "source_passage_id": default_passage_id or "",
            },
        )

    # Leaf clinical concepts without typed edges still need resolvable provenance.
    if default_passage_id and default_passage_id in store.nodes:
        for concept in data.get("concepts", []):
            if not concept.get("active", True):
                continue
            node_id = concept["concept_id"]
            if node_id not in store.nodes:
                continue
            if _has_terminology_mention(store, node_id):
                continue
            # Skip pure qualifier/attribute scaffolding keys.
            key = concept.get("key", "")
            if key.startswith("attr-") or key.startswith("severity-") or key.startswith(
                "laterality-"
            ):
                continue
            if key.startswith("negation-") or key.startswith("temporality-") or key.startswith(
                "certainty-"
            ):
                continue
            if key in {
                "course-acute",
                "infarction-morphology",
                "st-elevation",
                "heart-structure",
                "myocardium",
            }:
                continue
            store.add_edge(
                default_passage_id,
                node_id,
                "MENTIONS",
                {
                    "source_passage_id": default_passage_id,
                    "validation_status": "hand_verified",
                    "extraction_method": "terminology_projection",
                    "release_id": release_id,
                },
            )

    return store
