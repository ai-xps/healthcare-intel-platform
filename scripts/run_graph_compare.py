#!/usr/bin/env python3
"""Compare hand-verified graph paths with the text lists. Does not refit floors."""

from __future__ import annotations

from pathlib import Path

from hip.config import Settings
from hip.evaluate.resolve import load_jsonl, resolve_labels
from hip.service import RagService

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "benchmarks" / "graph_vs_text.md"

RELATIONAL = [
    {
        "id": "rel-soap",
        "question": "Which concepts does the soap-and-water-rather-than-gel claim mention?",
        "corpus": "healthcare_guidance",
        "claim_id": "claim:soap-when-gel-not-enough",
        "section_slug": "when-gel-is-not-enough",
        "concepts": {
            "concept:hand-hygiene",
            "concept:soap-and-water",
            "concept:alcohol-gel",
        },
    },
    {
        "id": "rel-cupboard",
        "question": "Which passage supports the locked medicines cupboard claim?",
        "corpus": "healthcare_guidance",
        "claim_id": "claim:cupboard-locked",
        "section_slug": "locked-cupboard",
        "concepts": {"concept:medicines-cupboard"},
    },
]


def _lexical_fused_note(misses: list[str]) -> str:
    """Say when lexical kept a gold span that fused top-5 dropped.

    The note is part of the recorded comparison. It does not retune floors.
    """
    listed = ", ".join(misses) if misses else "none"
    note = f"Lexical top-5 contains the gold span while fused top-5 does not: {listed}."
    if misses == ["dev-06"]:
        note += (
            " That row is the locked-cupboard span. It stays lexical rank 1 and falls to "
            "fused rank 6 because the synthetic ACS passage changes the vector list. "
            "The graph walk does not fire on that question wording, so the side module does "
            "not repair the miss. Floors are not refit to hide it."
        )
    return note


def _hit(passage_ids: list[str], gold: list[str], k: int = 5) -> str:
    if not gold:
        return "no gold span"
    head = set(passage_ids[:k])
    return "yes" if any(pid in head for pid in gold) else "no"


def main() -> None:
    settings = Settings(embedder="hash", rerank=False)
    service = RagService.create(settings, use_qdrant=False)
    rows = []
    for name in ("dev.jsonl", "heldout.jsonl"):
        rows.extend(resolve_labels(load_jsonl(ROOT / "eval" / name), service.passages))

    lines = [
        "# Graph paths beside the text baseline",
        "",
        "This is a teaching sample. Wilson intervals on the text baseline are wide. "
        "These rows are not a deployment effect estimate. "
        "Graph hits are not fused into reciprocal rank fusion, and they are not probabilities.",
        "",
        "Floors stay the ones chosen on `eval/dev.jsonl` by `scripts/run_eval.py`. "
        "This script does not refit them.",
        "",
        "## Passage membership",
        "",
        "Gold means the labelled source span resolved to a passage id. "
        "`graph` is yes when that passage id is in `graph_ids`.",
        "",
        "| id | gold passages | lexical top-5 | vector top-5 | fused top-5 | graph |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    graph_ahead = 0
    graph_tie_or_behind = 0
    comparable = 0
    lexical_outside_fused: list[str] = []
    for row in rows:
        gold = row.get("relevant_passage_ids") or []
        corpus = row.get("request_corpus", row.get("expected_corpus", "all"))
        _, debug, _ = service.retrieve(row["question"], corpus=corpus, top_k=5, include_graph=True)
        lexical = _hit(debug.lexical_ids, gold)
        vector = _hit(debug.vector_ids, gold)
        fused = _hit(debug.fused_ids, gold)
        graph = _hit(debug.graph_ids, gold)
        lines.append(
            f"| {row['id']} | {len(gold)} | {lexical} | {vector} | {fused} | {graph} |"
        )
        if gold:
            comparable += 1
            if lexical == "yes" and fused == "no":
                lexical_outside_fused.append(str(row["id"]))
            if graph == "yes" and fused == "no":
                graph_ahead += 1
            else:
                graph_tie_or_behind += 1

    lines.extend(
        [
            "",
            f"Labelled questions with a gold span: {comparable}.",
            f"Graph passage present when fused top-5 missed it: {graph_ahead}.",
            "Graph tied or behind the fused list, or the gold span is not a claim passage: "
            f"{graph_tie_or_behind}.",
            "",
            _lexical_fused_note(lexical_outside_fused),
            "",
            "A tie or a loss is an acceptable result. The claim passages are a subset of the "
            "same short documents BM25 already searches. "
            "This note does not hide text from the lexical index.",
            "",
            "## Relational paths",
            "",
            "Path correctness is exact equality on claim id, section slug, and concept ids. "
            "It is not Recall@k.",
            "",
        ]
    )
    for item in RELATIONAL:
        _, debug, _ = service.retrieve(item["question"], corpus=item["corpus"], top_k=5)
        ok = False
        if len(debug.graph_paths) == 1:
            path = debug.graph_paths[0]
            ok = (
                path.claim_ids == [item["claim_id"]]
                and path.section_slug == item["section_slug"]
                and set(path.related_concept_ids) == item["concepts"]
            )
        lines.append(f"- `{item['id']}`: {'exact path match' if ok else 'path mismatch'}.")

    lines.extend(
        [
            "",
            "Keyword mention edges for the laptop-handover section and the password-hygiene "
            "section stay in the store with `validation_status=keyword_rule`. "
            "They are not returned on these paths.",
            "",
            "`qualifiers_modelled` is false. "
            "Conditions inside a claim sentence are not qualifier nodes.",
            "",
        ]
    )
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
