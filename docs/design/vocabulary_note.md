# Vocabulary note

## Distinctions

| Term | Meaning here |
| --- | --- |
| Vocabulary / terminology | Controlled names and identifiers for concepts |
| Taxonomy | Broader/narrower classification hierarchy |
| Ontology | Formal model of classes, properties, and logical axioms |
| Knowledge graph | Graph of entities and relations with provenance; may use an ontology but need not |
| Property-graph schema | Labels, relationship types, and properties in a graph database |
| Bayesian network | Probabilistic model over random variables and conditional dependencies |

## Competency questions

1. Which passage supports this claim?
2. Which two labels name the same concept?
3. Can the graph say the claim is probable?

Answers in this build: (1) via `SUPPORTED_BY` and the passage id on the claim path; (2) not represented — a false `SAME_AS` was removed; (3) no. A graph relation is not a probability. The teaching posterior is a separate model, and it appears only when the request sets `include_bayesian`. It does not decide the quote.

Terminology competency questions for the synthetic ACS slice live in [clinical-term-kg](https://github.com/ai-xps/clinical-term-kg) (`docs/COMPETENCY_QUESTIONS.md`) and are scored in `docs/benchmarks/terminology_vs_text.md`.
