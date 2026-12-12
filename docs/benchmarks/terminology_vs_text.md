# Terminology vs text

**Not clinically validated.** Synthetic ACS labels only.

Freeze hash (dev): `a0aac8046e6b8a23786184f6e0eeb7bc95bbafff7c17546720d8c5d3b66b4b69`
Freeze hash (held-out): `d99cecf3d5762f241bbe24b6db09a375d8e96d7d9fdfd4d6a32b2871449ab633`
Projection hash: `a88afd6928851bf058b9db8d5a0f7f6c0e11941309e9804ecca147a4410fea95`
Ontology version IRI: `https://clinical-term-kg.local/ontology/synthetic-acs/2026.12.1`

## Rung

Numbers below are **measured** (freeze hash present) and **defensible** (losses and single-annotator limit stated).

## Normalisation (ctkg)

| Split | n | concept recall | qualifier exact | negation | p50 ms | p95 ms |
| --- | --- | --- | --- | --- | --- | --- |
| dev | 10 | 1.0 | 1.0 | 1.0 | 0.045 | 0.065 |
| held-out | 8 | 1.0 | 1.0 | 1.0 | 0.035 | 0.064 |

## Retrieval ablations (held-out surfaces as questions)

Fusion unchanged. Quote still comes from the text path.

- Lexical hit rate: **0.5**
- Terminology path hit rate: **1.0**
- Negation preservation (terminology): **1.0**
- Provenance completeness: **1.0**

## Recorded losses (at least three)

- specified teaching residual: terminology paths do not enter fusion, so they cannot improve the published text-baseline number
- specified teaching residual: single annotator and small n; rates are descriptive, not clinical performance
- specified teaching residual: synthetic ACS slice only — no procedure/substance/organism axis and no licensed SNOMED CT

## Limits

- Single annotator; small n.
- Synthetic chest-pain slice only.
- Terminology paths do not change fusion or the quote (ADR 0011).
- Intervals are not claimed; rates are descriptive.
