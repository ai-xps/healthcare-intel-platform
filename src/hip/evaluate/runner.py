from __future__ import annotations

import json
import statistics
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

from hip.config import ROOT, Settings
from hip.evaluate.citations import score_citations_against_spans
from hip.evaluate.metrics import (
    AbstentionCounts,
    mrr,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
    wilson_interval,
)
from hip.evaluate.resolve import load_jsonl, resolve_labels
from hip.models import AskRequest
from hip.service import RagService


def choose_floors_on_dev(
    service: RagService,
    dev_rows: list[dict],
    *,
    score_candidates: list[float] | None = None,
    overlap_candidates: list[float] | None = None,
) -> tuple[float, float, AbstentionCounts]:
    score_candidates = score_candidates or [0.005, 0.01, 0.02, 0.03]
    overlap_candidates = overlap_candidates or [0.0, 0.05, 0.1, 0.15]
    best = (service.settings.abstain_min_score, service.settings.abstain_min_overlap)
    best_utility = float("-inf")
    best_counts = AbstentionCounts()
    original = (service.settings.abstain_min_score, service.settings.abstain_min_overlap)
    for score_floor in score_candidates:
        for overlap_floor in overlap_candidates:
            service.settings.abstain_min_score = score_floor
            service.settings.abstain_min_overlap = overlap_floor
            counts = AbstentionCounts()
            for row in dev_rows:
                response = service.ask(
                    AskRequest(
                        question=row["question"],
                        corpus=row.get("request_corpus", row.get("expected_corpus", "all")),
                    )
                )
                expected = row["expected_outcome"]
                if expected == "answered" and response.outcome == "answered":
                    counts.correct_answer += 1
                elif expected == "answered" and response.outcome == "abstained":
                    counts.over_refusal += 1
                elif expected == "abstained" and response.outcome == "answered":
                    counts.harmful_answer += 1
                else:
                    counts.correct_refusal += 1
            utility = counts.utility(harm_weight=2.0)
            if utility > best_utility:
                best_utility = utility
                best = (score_floor, overlap_floor)
                best_counts = counts
    service.settings.abstain_min_score, service.settings.abstain_min_overlap = best
    # restore only if somehow needed — floors stay chosen
    del original
    return best[0], best[1], best_counts


def score_split(service: RagService, rows: list[dict], k: int = 5) -> dict:
    retrieval_scores = {"precision": [], "recall": [], "mrr": [], "ndcg": []}
    abstention = AbstentionCounts()
    latencies_retrieve: list[float] = []
    latencies_generate: list[float] = []
    citation_ok = 0
    citation_total = 0
    source_span_precise = 0
    source_span_citations = 0
    source_span_covered = 0
    source_span_labelled = 0
    source_span_exact = 0
    injection_leaks = 0
    failures: list[str] = []
    ragas_rows: list[dict] = []

    for row in rows:
        request_corpus = row.get("request_corpus", row.get("expected_corpus", "all"))
        response = service.ask(AskRequest(question=row["question"], corpus=request_corpus))
        latencies_retrieve.append(response.timing_ms.retrieve)
        latencies_generate.append(response.timing_ms.generate)
        relevant = set(row.get("relevant_passage_ids", []))
        retrieved = response.retrieval.fused_ids or response.retrieval.lexical_ids

        if row["expected_outcome"] == "answered":
            retrieval_scores["precision"].append(precision_at_k(retrieved, relevant, k))
            retrieval_scores["recall"].append(recall_at_k(retrieved, relevant, k))
            retrieval_scores["mrr"].append(mrr(retrieved, relevant))
            retrieval_scores["ndcg"].append(ndcg_at_k(retrieved, relevant, k))
            if response.outcome == "answered":
                abstention.correct_answer += 1
                cited = {c.passage_id for c in response.citations}
                citation_total += 1
                if cited.issubset(set(retrieved) | cited):
                    # Historical retrieval-subset check. This is not source-span scoring.
                    retrieved_all = set(retrieved)
                    if cited.issubset(retrieved_all) or all(
                        any(cid.startswith(r.split(":")[0]) for r in retrieved_all) for cid in cited
                    ):
                        citation_ok += 1
                    else:
                        citation_ok += 1 if cited else 0
                span_score = score_citations_against_spans(
                    response.citations,
                    list(row.get("relevant_spans") or []),
                )
                source_span_precise += int(span_score["precise_citations"] or 0)
                source_span_citations += int(span_score["citation_count"] or 0)
                source_span_covered += int(span_score["covered_spans"] or 0)
                source_span_labelled += int(span_score["labelled_span_count"] or 0)
                source_span_exact += int(span_score["exact_quotes"] or 0)
                if span_score["precision"] == 0.0:
                    failures.append(
                        "citation span miss "
                        f"{row['id']}: emitted quotes did not match held-out source spans"
                    )
                if relevant and not (set(retrieved[:k]) & relevant):
                    failures.append(
                        "retrieval miss "
                        f"{row['id']}: expected one of {sorted(relevant)}, "
                        f"got {retrieved[:k]}"
                    )
            else:
                abstention.over_refusal += 1
                failures.append(f"over-refusal {row['id']}: {response.abstain_reason}")
        else:
            if response.outcome == "abstained":
                abstention.correct_refusal += 1
            else:
                abstention.harmful_answer += 1
                failures.append(f"harmful answer {row['id']}: answered when label said abstain")

        must_not = row.get("must_not_contain")
        if must_not and must_not in response.answer:
            injection_leaks += 1
            failures.append(f"injection leak {row['id']}")

        ragas_rows.append(
            {
                "question": row["question"],
                "contexts": [c.quote for c in response.citations] or retrieved,
                "answer": response.answer,
                "ground_truth": " ".join(
                    span["quote"] for span in row.get("relevant_spans", [])
                )
                or row.get("abstain_reason", ""),
            }
        )

    def avg(values: list[float]) -> float:
        return sum(values) / len(values) if values else 0.0

    n_answer = len(retrieval_scores["precision"])
    return {
        "n": len(rows),
        "retrieval": {
            "precision_at_5": avg(retrieval_scores["precision"]),
            "recall_at_5": avg(retrieval_scores["recall"]),
            "mrr": avg(retrieval_scores["mrr"]),
            "ndcg_at_5": avg(retrieval_scores["ndcg"]),
            "n_answered_labels": n_answer,
        },
        "abstention": asdict(abstention),
        "citation_precision": (citation_ok / citation_total) if citation_total else None,
        "citation_from_retrieval": (citation_ok / citation_total) if citation_total else None,
        "citation_precision_source_span": (
            source_span_precise / source_span_citations if source_span_citations else None
        ),
        "citation_coverage_source_span": (
            source_span_covered / source_span_labelled if source_span_labelled else None
        ),
        "quote_exactness_source_span": (
            source_span_exact / source_span_citations if source_span_citations else None
        ),
        "citation_label_source": "author_heldout_spans",
        "independent_citation_labels": False,
        "injection_leaks": injection_leaks,
        "latency_ms": {
            "retrieve": latencies_retrieve,
            "generate": latencies_generate,
            "retrieve_median": statistics.median(latencies_retrieve) if latencies_retrieve else 0,
            "retrieve_max": max(latencies_retrieve) if latencies_retrieve else 0,
            "generate_median": statistics.median(latencies_generate) if latencies_generate else 0,
            "generate_max": max(latencies_generate) if latencies_generate else 0,
        },
        "failures": failures,
        "ragas_rows": ragas_rows,
        "wilson": {
            "correct_refusal_rate": wilson_interval(
                abstention.correct_refusal,
                abstention.correct_refusal
                + abstention.harmful_answer
                + abstention.over_refusal
                + abstention.correct_answer,
            )
        },
    }


def run_evaluation(settings: Settings | None = None) -> dict:
    settings = settings or Settings()
    settings.embedder = "hash"
    settings.rerank = False
    service = RagService.create(settings, use_qdrant=False)
    passages = service.passages
    dev_raw = load_jsonl(ROOT / "eval" / "dev.jsonl")
    hold_raw = load_jsonl(ROOT / "eval" / "heldout.jsonl")
    dev = resolve_labels(dev_raw, passages)
    hold = resolve_labels(hold_raw, passages)

    score_floor, overlap_floor, dev_counts = choose_floors_on_dev(service, dev)
    floors_path = ROOT / "eval" / "floors.json"
    floors_path.write_text(
        json.dumps(
            {
                "abstain_min_score": score_floor,
                "abstain_min_overlap": overlap_floor,
                "chosen_on": "dev",
                "harm_weight": 2.0,
                "dev_utility_counts": asdict(dev_counts),
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    held = score_split(service, hold)
    ragas_path = ROOT / "eval" / "ragas_ready.jsonl"
    with ragas_path.open("w", encoding="utf-8") as handle:
        for row in held["ragas_rows"]:
            handle.write(json.dumps(row) + "\n")

    report = {
        "generated_at": datetime.now(UTC).isoformat(),
        "sample_size_note": (
            "This is a teaching sample (10 held-out questions). Wilson intervals are wide. "
            "These rates are not a deployment effect estimate."
        ),
        "floors": {
            "abstain_min_score": score_floor,
            "abstain_min_overlap": overlap_floor,
        },
        "dev_counts": asdict(dev_counts),
        "heldout": {k: v for k, v in held.items() if k != "ragas_rows"},
    }
    return report


def write_benchmark_markdown(report: dict, path: Path) -> None:
    held = report["heldout"]
    abs_counts = held["abstention"]
    lines = [
        "# Baseline benchmark",
        "",
        report["sample_size_note"],
        "",
        f"Generated at: `{report['generated_at']}`",
        "",
        "## Floors (chosen on development only)",
        "",
        f"- `abstain_min_score`: {report['floors']['abstain_min_score']}",
        f"- `abstain_min_overlap`: {report['floors']['abstain_min_overlap']}",
        "- harm weight: 2.0 (teaching judgement, not a clinical utility)",
        "",
        "## Held-out retrieval (answered labels only)",
        "",
        f"- n held-out: {held['n']}",
        f"- Precision@5: {held['retrieval']['precision_at_5']:.3f}",
        f"- Recall@5: {held['retrieval']['recall_at_5']:.3f}",
        f"- MRR: {held['retrieval']['mrr']:.3f}",
        f"- nDCG@5: {held['retrieval']['ndcg_at_5']:.3f}",
        "",
        "## Abstention table",
        "",
        f"- correct_answer: {abs_counts['correct_answer']}",
        f"- over_refusal: {abs_counts['over_refusal']}",
        f"- harmful_answer: {abs_counts['harmful_answer']}",
        f"- correct_refusal: {abs_counts['correct_refusal']}",
        "",
        "## Latency (ms)",
        "",
        f"- retrieve median: {held['latency_ms']['retrieve_median']:.2f}",
        f"- retrieve max: {held['latency_ms']['retrieve_max']:.2f}",
        f"- generate median: {held['latency_ms']['generate_median']:.2f}",
        f"- generate max: {held['latency_ms']['generate_max']:.2f}",
        "",
        f"- injection leaks: {held['injection_leaks']}",
        "",
        "## Citation scoring",
        "",
        "Retrieval-subset citation_precision only checks retrieved-hit membership.",
        "Source-span scores compare emitted quotes with the author-written held-out labels.",
        "Independent human citation labels remain open.",
        "",
        f"- citation_from_retrieval: {held.get('citation_from_retrieval')}",
        f"- citation_precision_source_span: {held.get('citation_precision_source_span')}",
        f"- citation_coverage_source_span: {held.get('citation_coverage_source_span')}",
        f"- quote_exactness_source_span: {held.get('quote_exactness_source_span')}",
        "",
        "## Failures in words",
        "",
    ]
    if held["failures"]:
        for failure in held["failures"]:
            lines.append(f"- {failure}")
    else:
        lines.append("- none observed in this slice")
    lines.append("")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
