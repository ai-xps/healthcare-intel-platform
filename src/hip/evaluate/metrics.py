from __future__ import annotations

import math
from dataclasses import dataclass


def wilson_interval(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n <= 0:
        return (0.0, 0.0)
    p = successes / n
    denom = 1 + z**2 / n
    centre = p + z**2 / (2 * n)
    margin = z * math.sqrt(p * (1 - p) / n + z**2 / (4 * n**2))
    low = (centre - margin) / denom
    high = (centre + margin) / denom
    return (max(0.0, low), min(1.0, high))


def precision_at_k(retrieved: list[str], relevant: set[str], k: int) -> float:
    top = retrieved[:k]
    if not top:
        return 0.0
    return sum(1 for item in top if item in relevant) / len(top)


def recall_at_k(retrieved: list[str], relevant: set[str], k: int) -> float:
    if not relevant:
        return 0.0
    top = set(retrieved[:k])
    return len(top & relevant) / len(relevant)


def mrr(retrieved: list[str], relevant: set[str]) -> float:
    for index, item in enumerate(retrieved, start=1):
        if item in relevant:
            return 1.0 / index
    return 0.0


def ndcg_at_k(retrieved: list[str], relevant: set[str], k: int) -> float:
    def dcg(ids: list[str]) -> float:
        total = 0.0
        for index, item in enumerate(ids[:k], start=1):
            rel = 1.0 if item in relevant else 0.0
            total += rel / math.log2(index + 1)
        return total

    # Ideal ordering: all relevant first
    ideal_ids = list(relevant) + [x for x in retrieved if x not in relevant]
    ideal_score = dcg(ideal_ids)
    if ideal_score == 0:
        return 0.0
    return dcg(retrieved) / ideal_score


@dataclass
class AbstentionCounts:
    correct_answer: int = 0
    over_refusal: int = 0
    harmful_answer: int = 0
    correct_refusal: int = 0

    def utility(self, harm_weight: float = 2.0) -> float:
        correct = self.correct_answer + self.correct_refusal
        return correct - harm_weight * self.harmful_answer
