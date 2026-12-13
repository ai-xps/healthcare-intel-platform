from __future__ import annotations

from hip.graph.store import GraphStore
from hip.models import Passage, QualifierHit, TerminologyPath, TerminologyStep


def _concept_matches(node: dict, question: str) -> bool:
    from hip.retrieve.lexical import tokenize

    question_tokens = set(tokenize(question))
    phrases = [str(node.get("preferred_label", ""))]
    phrases.extend(str(item) for item in node.get("synonyms") or [])
    code = str(node.get("terminology_code") or "")
    if code:
        phrases.append(code.lower())
    key = str(node.get("concept_id") or node.get("id") or "").removeprefix("concept:")
    if key:
        phrases.append(key.replace("-", " "))
    for phrase in phrases:
        phrase_tokens = set(tokenize(phrase))
        if phrase_tokens and phrase_tokens <= question_tokens:
            return True
    lower = question.lower().strip()
    label = str(node.get("preferred_label", "")).lower()
    if label and label in lower:
        return True
    # Exact pathway-unrelated short label equality (e.g. "troponin", "diaphoresis").
    if label and lower == label:
        return True
    synonyms = [str(s).lower() for s in (node.get("synonyms") or [])]
    if lower in synonyms:
        return True
    return False


def _path_from_concept(
    store: GraphStore,
    node: dict,
    question: str,
    passages_by_id: dict[str, Passage],
    allowed_document_ids: set[str] | None,
    *,
    mapping_state: str = "accepted",
) -> TerminologyPath | None:
    concept_id = str(node["id"])
    steps: list[TerminologyStep] = []
    for edge, dest in store.neighbors(concept_id, direction="out"):
        rel_type = edge.get("type")
        if rel_type in {"MENTIONS", "HAS_PASSAGE", "SUPPORTED_BY", "DERIVED_FROM", "MAPS_TO"}:
            continue
        props = edge.get("properties") or {}
        passage_id = str(props.get("source_passage_id") or "")
        if not passage_id or passage_id not in passages_by_id:
            continue
        passage = passages_by_id[passage_id]
        if allowed_document_ids is not None and passage.document_id not in allowed_document_ids:
            continue
        steps.append(
            TerminologyStep(
                relationship_type=str(rel_type),
                destination_id=str(dest["id"]),
                relationship_group=int(props.get("relationship_group") or 0),
                characteristic_type=str(props.get("characteristic_type") or "stated"),
                source_passage_id=passage_id,
                validation_status=str(props.get("validation_status") or "hand_verified"),
                release_id=str(props.get("release_id") or node.get("release_id") or ""),
            )
        )
    if not steps:
        for edge, src in store.neighbors(concept_id, rel_types={"MENTIONS"}, direction="in"):
            if src.get("label") != "Passage":
                continue
            props = edge.get("properties") or {}
            if props.get("extraction_method") != "terminology_projection":
                continue
            passage_id = str(src["id"])
            passage = passages_by_id.get(passage_id)
            if passage is None:
                continue
            if allowed_document_ids is not None and passage.document_id not in allowed_document_ids:
                continue
            steps.append(
                TerminologyStep(
                    relationship_type="MENTIONS",
                    destination_id=concept_id,
                    relationship_group=0,
                    characteristic_type="stated",
                    source_passage_id=passage_id,
                    validation_status="hand_verified",
                    release_id=str(props.get("release_id") or node.get("release_id") or ""),
                )
            )
            break
    if not steps:
        return None

    qualifiers: list[QualifierHit] = []
    lower_q = question.lower()
    if any(tok in lower_q for tok in ("no ", "denies", "without", "absent")):
        qualifiers.append(QualifierHit(kind="negation", value="absent"))
    if "suspected" in lower_q or "possible" in lower_q:
        qualifiers.append(QualifierHit(kind="certainty", value="suspected"))
    if "confirmed" in lower_q:
        qualifiers.append(QualifierHit(kind="certainty", value="confirmed"))
    for step in steps:
        if step.relationship_type == "HAS_SEVERITY":
            qualifiers.append(QualifierHit(kind="severity", value=step.destination_id))
        if step.relationship_type == "HAS_LATERALITY":
            qualifiers.append(QualifierHit(kind="laterality", value=step.destination_id))

    primary = steps[0]
    passage = passages_by_id[primary.source_passage_id]
    return TerminologyPath(
        start_concept_id=concept_id,
        steps=steps[:5],
        qualifiers=qualifiers,
        mapping_state=mapping_state,
        release_id=primary.release_id or str(node.get("release_id") or ""),
        source_passage_id=primary.source_passage_id,
        passage_id=primary.source_passage_id,
        document_id=passage.document_id,
        section_slug=passage.section_slug,
        audit_rule_id="rule:terminology-path-v1",
    )


def terminology_assisted_retrieve(
    store: GraphStore,
    question: str,
    passages_by_id: dict[str, Passage],
    *,
    allowed_document_ids: set[str] | None = None,
    limit: int = 5,
) -> list[TerminologyPath]:
    """Walk synthetic terminology concepts to provenance passages.

    Does not enter fusion. Does not change the quote. Qualifiers are modelled.
    """
    paths: list[TerminologyPath] = []
    seen: set[str] = set()
    q = question.strip()

    # Pathway-code hits via Mapping nodes (accepted only).
    for mapping in store.nodes_by_label("Mapping"):
        if str(mapping.get("pathway_code", "")).lower() != q.lower():
            continue
        if mapping.get("state") != "accepted":
            continue
        concept_id = str(mapping.get("concept_id") or "")
        node = store.nodes.get(concept_id)
        if node is None or node.get("active") is False:
            continue
        path = _path_from_concept(
            store,
            node,
            question,
            passages_by_id,
            allowed_document_ids,
            mapping_state="accepted",
        )
        if path is None:
            continue
        if concept_id in seen:
            continue
        seen.add(concept_id)
        paths.append(path)
        if len(paths) >= limit:
            return paths

    for node in store.nodes_by_label("Concept"):
        if node.get("vocabulary") != "synthetic-acs":
            continue
        if node.get("active") is False:
            continue
        concept_id = str(node["id"])
        if concept_id in seen:
            continue
        if not _concept_matches(node, question):
            continue
        path = _path_from_concept(
            store,
            node,
            question,
            passages_by_id,
            allowed_document_ids,
        )
        if path is None:
            continue
        seen.add(concept_id)
        paths.append(path)
        if len(paths) >= limit:
            break
    return paths
