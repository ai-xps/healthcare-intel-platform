# Baseline benchmark

This is a teaching sample (10 held-out questions). Wilson intervals are wide. These rates are not a deployment effect estimate.

Generated at: `2026-12-28T08:59:23.584308+00:00`

## Floors (chosen on development only)

- `abstain_min_score`: 0.005
- `abstain_min_overlap`: 0.05
- harm weight: 2.0 (teaching judgement, not a clinical utility)

## Held-out retrieval (answered labels only)

- n held-out: 10
- Precision@5: 0.200
- Recall@5: 1.000
- MRR: 0.667
- nDCG@5: 0.749

## Abstention table

- correct_answer: 4
- over_refusal: 2
- harmful_answer: 0
- correct_refusal: 4

## Latency (ms)

- retrieve median: 0.22
- retrieve max: 0.24
- generate median: 0.00
- generate max: 0.02

- injection leaks: 0

## Citation scoring

Retrieval-subset citation_precision only checks retrieved-hit membership.
Source-span scores compare emitted quotes with the author-written held-out labels.
Independent human citation labels remain open.

- citation_from_retrieval: 1.0
- citation_precision_source_span: 0.75
- citation_coverage_source_span: 0.75
- quote_exactness_source_span: 0.75

## Failures in words

- over-refusal hold-02: weak_support
- over-refusal hold-03: weak_support
- citation span miss hold-05: emitted quotes did not match held-out source spans

