# Bayesian network (design only — not implemented)

Entry ticket: the graph can return a passage for a claim.

## Probability question

Given observed evidence features about a statement, what is the posterior distribution over `EvidenceSupport`?

This is an educational evidence-support model. It is not a diagnosis, triage, or prescribing model.

## Candidate variables

- `SourceAuthority`
- `TemporalApplicability`
- `ConceptMatchQuality`
- `IndependentCorroboration`
- `EvidenceConsistency`
- `EvidenceSupport` (target)

## Dependency assumptions (arrows)

Recorded as assumptions, not as proven causes:

- SourceAuthority → EvidenceSupport
- TemporalApplicability → EvidenceSupport
- ConceptMatchQuality → EvidenceSupport
- IndependentCorroboration → EvidenceConsistency
- EvidenceConsistency → EvidenceSupport
- ConceptMatchQuality → IndependentCorroboration

No CPD numbers are invented in this note. CPDs will be documented when a pgmpy implementation starts.

## Boundaries

- A knowledge-graph edge is not a Bayesian-network edge.
- An LLM extraction score is not a calibrated probability.
- Conditional dependence is not a semantic relation and is not, by itself, causation.
- Implementation later: `pgmpy`, exact inference first, sensitivity on priors.
