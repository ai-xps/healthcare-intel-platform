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

Answers intended by this design: (1) via `SUPPORTED_BY` / passage ids; (2) via `SAME_AS` with mapping provenance; (3) **no** — probability belongs to a separately specified Bayesian network, not to a semantic edge.
