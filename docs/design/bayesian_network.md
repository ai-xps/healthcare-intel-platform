# Bayesian network

`ask` calls this model when `include_bayesian` and `HIP_ENABLE_BAYESIAN` are both true. The implementation is `src/hip/bayesian/network.py`. The default request leaves the posterior off. It does not decide the answer. The arrows below are still assumptions, not proven causes. The CPD numbers live in the code as teaching priors, not in this note.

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

No CPD numbers are copied into this note. The teaching numbers are the root tables, the two conditional tables, and the softmax weights in `EvidenceSupportNetwork`. Inference enumerates the joint. `pgmpy` is not a dependency, because a second engine previously disagreed with these tables and the state space does not need one.

## Boundaries

- A knowledge-graph edge is not a Bayesian-network edge.
- An LLM extraction score is not a calibrated probability.
- Conditional dependence is not a semantic relation and is not, by itself, causation.
- `sensitivity` flips one parent and reruns inference. It is not called by `ask`.
