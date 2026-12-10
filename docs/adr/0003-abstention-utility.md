# ADR 0003 — Abstention floors and utility

## Decision

Choose `abstain_min_score` and `abstain_min_overlap` on the development split only, maximising  
`correct_outcomes - 2 * harmful_answers`. Freeze floors before the single held-out look.

## Why

The weight `2` is an explicit teaching value judgement: answering when we should abstain is worse than abstaining. It is not a clinical utility weight.

## Status

Accepted.
