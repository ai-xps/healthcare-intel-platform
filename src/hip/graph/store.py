from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class GraphStore:
    """In-memory property graph used by tests and the default API path."""

    nodes: dict[str, dict[str, Any]] = field(default_factory=dict)
    edges: list[dict[str, Any]] = field(default_factory=list)

    def upsert_node(self, node_id: str, label: str, properties: dict[str, Any]) -> None:
        self.nodes[node_id] = {"id": node_id, "label": label, **properties}

    def add_edge(
        self,
        source_id: str,
        target_id: str,
        rel_type: str,
        properties: dict[str, Any] | None = None,
    ) -> None:
        if source_id not in self.nodes or target_id not in self.nodes:
            raise ValueError(f"Cannot add {rel_type}: missing endpoint")
        self.edges.append(
            {
                "source": source_id,
                "target": target_id,
                "type": rel_type,
                "properties": properties or {},
            }
        )

    def nodes_by_label(self, label: str) -> list[dict[str, Any]]:
        return [n for n in self.nodes.values() if n.get("label") == label]

    def neighbors(
        self,
        node_id: str,
        *,
        rel_types: set[str] | None = None,
        direction: str = "out",
    ) -> list[tuple[dict[str, Any], dict[str, Any]]]:
        results: list[tuple[dict[str, Any], dict[str, Any]]] = []
        for edge in self.edges:
            if rel_types and edge["type"] not in rel_types:
                continue
            if direction in {"out", "both"} and edge["source"] == node_id:
                results.append((edge, self.nodes[edge["target"]]))
            if direction in {"in", "both"} and edge["target"] == node_id:
                results.append((edge, self.nodes[edge["source"]]))
        return results

    def find_concepts_matching(self, query: str) -> list[dict[str, Any]]:
        """Match when every token of a label or one synonym is in the question.

        One shared token is not a match. "password hygiene" does not select "hand hygiene".
        """
        from hip.retrieve.lexical import tokenize

        question_tokens = set(tokenize(query))
        hits: list[dict[str, Any]] = []
        for node in self.nodes_by_label("Concept"):
            phrases = [str(node.get("preferred_label", ""))]
            phrases.extend(str(item) for item in node.get("synonyms") or [])
            for phrase in phrases:
                phrase_tokens = set(tokenize(phrase))
                if phrase_tokens and phrase_tokens <= question_tokens:
                    hits.append(node)
                    break
        return hits

    def supporting_passages_for_concept(self, concept_id: str) -> list[str]:
        passage_ids: list[str] = []
        for edge, node in self.neighbors(concept_id, rel_types={"MENTIONS"}, direction="in"):
            if node.get("label") == "Passage":
                passage_ids.append(node["id"])
        return passage_ids

    def multi_hop_paths(
        self,
        start_concept_id: str,
        *,
        max_hops: int = 2,
    ) -> list[dict[str, Any]]:
        """
        Bounded multi-hop: Concept <-MENTIONS- Passage -MENTIONS-> Concept'
        then Claim -SUPPORTED_BY-> Passage.
        """
        paths: list[dict[str, Any]] = []
        start = self.nodes.get(start_concept_id)
        if not start:
            return paths
        for edge1, passage in self.neighbors(
            start_concept_id, rel_types={"MENTIONS"}, direction="in"
        ):
            if passage.get("label") != "Passage":
                continue
            related_concepts = []
            for edge2, concept in self.neighbors(
                passage["id"], rel_types={"MENTIONS"}, direction="out"
            ):
                if concept["id"] == start_concept_id:
                    continue
                if concept.get("label") == "Concept":
                    related_concepts.append(concept)
            claims = []
            for edge3, claim in self.neighbors(
                passage["id"], rel_types={"SUPPORTED_BY"}, direction="in"
            ):
                if claim.get("label") == "Claim":
                    claims.append(claim)
            paths.append(
                {
                    "start_concept": start,
                    "passage_id": passage["id"],
                    "passage_section": passage.get("section"),
                    "related_concepts": related_concepts,
                    "claims": claims,
                    "hops": 1 if not related_concepts else min(2, max_hops),
                }
            )
        return paths

    def provenance_coverage(self) -> float:
        """Fraction of edges whose source_passage_id is an ingested passage node.

        Every edge type is in the denominator. An edge type is not covered by type alone.
        """
        if not self.edges:
            return 1.0
        passage_ids = {node["id"] for node in self.nodes.values() if node.get("label") == "Passage"}
        covered = 0
        for edge in self.edges:
            source_passage_id = edge.get("properties", {}).get("source_passage_id")
            if source_passage_id in passage_ids:
                covered += 1
        return covered / len(self.edges)
