# Baseline benchmark

This is a teaching sample (10 held-out questions). Wilson intervals are wide. These rates are not a deployment effect estimate.

Generated at: `2026-12-10T15:55:17.944302+00:00`

## Floors (chosen on development only)

- `abstain_min_score`: 0.005
- `abstain_min_overlap`: 0.05
- harm weight: 2.0 (teaching judgement, not a clinical utility)

## Held-out retrieval (answered labels only)

- n held-out: 10
- Precision@5: 0.200
- Recall@5: 1.000
- MRR: 0.708
- nDCG@5: 0.782

## Abstention table

- correct_answer: 5
- over_refusal: 1
- harmful_answer: 0
- correct_refusal: 4

## Latency (ms)

- retrieve median: 0.09
- retrieve max: 0.11
- generate median: 0.01
- generate max: 0.02

- injection leaks: 0

## Failures in words

- over-refusal hold-03: weak_support

