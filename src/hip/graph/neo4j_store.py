from __future__ import annotations

import re
from typing import Any

from hip.graph.store import GraphStore

# Labels and relationship types are interpolated into Cypher. They must be
# identifiers we minted, never question text.
_IDENTIFIER = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")


def _require_identifier(value: str, kind: str) -> str:
    if not _IDENTIFIER.fullmatch(value):
        raise ValueError(f"Refusing Neo4j {kind} that is not a plain identifier")
    return value


def export_to_neo4j(store: GraphStore, uri: str, user: str, password: str) -> dict[str, int]:
    """
    Optional sync of the in-memory graph into Neo4j.
    The runtime default remains the in-memory store so tests need no Docker.
    Ask does not read Neo4j. A failed export must not replace the memory store.
    """
    for node in store.nodes.values():
        _require_identifier(str(node["label"]), "label")
    for edge in store.edges:
        _require_identifier(str(edge["type"]), "relationship type")

    from neo4j import GraphDatabase

    driver = GraphDatabase.driver(uri, auth=(user, password))
    node_count = 0
    edge_count = 0
    with driver.session() as session:
        session.run("MATCH (n) DETACH DELETE n")
        for node in store.nodes.values():
            label = node["label"]
            props = {
                k: v
                for k, v in node.items()
                if k != "label" and not isinstance(v, list | dict)
            }
            # Store synonyms as a joined string for Neo4j simplicity.
            if isinstance(node.get("synonyms"), list):
                props["synonyms"] = "|".join(node["synonyms"])
            session.run(
                f"MERGE (n:{label} {{id: $id}}) SET n += $props",
                id=node["id"],
                props=props,
            )
            node_count += 1
        for edge in store.edges:
            session.run(
                f"""
                MATCH (a {{id: $source}}), (b {{id: $target}})
                MERGE (a)-[r:{edge["type"]}]->(b)
                SET r += $props
                """,
                source=edge["source"],
                target=edge["target"],
                props={k: str(v) for k, v in edge.get("properties", {}).items()},
            )
            edge_count += 1
    driver.close()
    return {"nodes": node_count, "edges": edge_count}


def load_summary(store: GraphStore) -> dict[str, Any]:
    return {
        "nodes": len(store.nodes),
        "edges": len(store.edges),
        "concepts": len(store.nodes_by_label("Concept")),
        "claims": len(store.nodes_by_label("Claim")),
        "provenance_coverage": store.provenance_coverage(),
    }
