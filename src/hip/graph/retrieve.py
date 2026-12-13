from __future__ import annotations

from hip.graph.store import GraphStore
from hip.models import GraphPath, Passage, ScoredPassage


def graph_assisted_retrieve(
    store: GraphStore,
    question: str,
    passages_by_id: dict[str, Passage],
    *,
    allowed_document_ids: set[str] | None = None,
    limit: int = 5,
) -> tuple[list[ScoredPassage], list[GraphPath]]:
    """
    Walk hand-verified claims only.

    Concept <-MENTIONS- Claim -SUPPORTED_BY-> Passage.
    A document outside allowed_document_ids is dropped before the path is kept.
    Keyword mention edges stay in the store and are not returned.
    The score on a hit is not a fusion score and is not a probability.
    """
    concepts = store.find_concepts_matching(question)
    paths: list[GraphPath] = []
    seen_claims: set[str] = set()
    path_cap = min(3, limit)
    for concept in concepts:
        concept_id = str(concept["id"])
        for edge, claim in store.neighbors(concept_id, rel_types={"MENTIONS"}, direction="in"):
            if claim.get("label") != "Claim":
                continue
            if edge.get("properties", {}).get("validation_status") != "hand_verified":
                continue
            claim_id = str(claim["id"])
            if claim_id in seen_claims:
                continue
            support: tuple[dict, dict] | None = None
            for support_edge, passage_node in store.neighbors(
                claim_id, rel_types={"SUPPORTED_BY"}, direction="out"
            ):
                if passage_node.get("label") != "Passage":
                    continue
                if support_edge.get("properties", {}).get("validation_status") != "hand_verified":
                    continue
                support = (support_edge, passage_node)
                break
            if support is None:
                continue
            support_edge, passage_node = support
            passage_id = str(passage_node["id"])
            passage = passages_by_id.get(passage_id)
            if passage is None:
                continue
            if allowed_document_ids is not None and passage.document_id not in allowed_document_ids:
                continue
            related: list[str] = []
            for mention_edge, mentioned in store.neighbors(
                claim_id, rel_types={"MENTIONS"}, direction="out"
            ):
                if mentioned.get("label") != "Concept":
                    continue
                if mention_edge.get("properties", {}).get("validation_status") != "hand_verified":
                    continue
                related.append(str(mentioned["id"]))
            related_ids = sorted(set(related))
            source_passage_id = str(
                support_edge.get("properties", {}).get("source_passage_id", passage_id)
            )
            paths.append(
                GraphPath(
                    start_concept_id=concept_id,
                    passage_id=passage_id,
                    document_id=passage.document_id,
                    section_slug=passage.section_slug,
                    claim_ids=[claim_id],
                    related_concept_ids=related_ids,
                    hops=1 if len(related_ids) <= 1 else 2,
                    source_passage_id=source_passage_id,
                )
            )
            seen_claims.add(claim_id)
            if len(paths) >= path_cap:
                break
        if len(paths) >= path_cap:
            break

    hits: list[ScoredPassage] = []
    seen_passages: set[str] = set()
    for path in paths:
        if path.passage_id in seen_passages:
            continue
        hits.append(
            ScoredPassage(passage=passages_by_id[path.passage_id], score=1.0, source="graph")
        )
        seen_passages.add(path.passage_id)
    return hits[:limit], paths
