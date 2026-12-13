# Graph paths beside the text baseline

This is a teaching sample. Wilson intervals on the text baseline are wide. These rows are not a deployment effect estimate. Graph hits are not fused into reciprocal rank fusion, and they are not probabilities.

Floors stay the ones chosen on `eval/dev.jsonl` by `scripts/run_eval.py`. This script does not refit them.

## Passage membership

Gold means the labelled source span resolved to a passage id. `graph` is yes when that passage id is in `graph_ids`.

| id | gold passages | lexical top-5 | vector top-5 | fused top-5 | graph |
| --- | --- | --- | --- | --- | --- |
| dev-01 | 1 | yes | no | yes | yes |
| dev-02 | 1 | yes | no | yes | no |
| dev-03 | 1 | yes | no | yes | no |
| dev-04 | 1 | yes | no | yes | no |
| dev-05 | 1 | yes | yes | yes | no |
| dev-06 | 1 | yes | no | no | no |
| dev-07 | 2 | yes | yes | yes | no |
| dev-08 | 1 | yes | no | yes | no |
| dev-09 | 1 | yes | no | yes | no |
| dev-10 | 1 | yes | no | yes | no |
| dev-11 | 1 | yes | no | yes | no |
| dev-12 | 0 | no gold span | no gold span | no gold span | no gold span |
| dev-13 | 0 | no gold span | no gold span | no gold span | no gold span |
| dev-14 | 0 | no gold span | no gold span | no gold span | no gold span |
| dev-15 | 0 | no gold span | no gold span | no gold span | no gold span |
| dev-16 | 1 | yes | yes | yes | no |
| hold-01 | 1 | yes | yes | yes | no |
| hold-02 | 1 | yes | no | yes | no |
| hold-03 | 1 | yes | no | yes | no |
| hold-04 | 1 | yes | yes | yes | no |
| hold-05 | 1 | yes | yes | yes | no |
| hold-06 | 0 | no gold span | no gold span | no gold span | no gold span |
| hold-07 | 0 | no gold span | no gold span | no gold span | no gold span |
| hold-08 | 0 | no gold span | no gold span | no gold span | no gold span |
| hold-09 | 0 | no gold span | no gold span | no gold span | no gold span |
| hold-10 | 1 | yes | yes | yes | no |

Labelled questions with a gold span: 18.
Graph passage present when fused top-5 missed it: 0.
Graph tied or behind the fused list, or the gold span is not a claim passage: 18.

Lexical top-5 contains the gold span while fused top-5 does not: dev-06. That row is the locked-cupboard span. It stays lexical rank 1 and falls to fused rank 6 because the synthetic ACS passage changes the vector list. The graph walk does not fire on that question wording, so the side module does not repair the miss. Floors are not refit to hide it.

A tie or a loss is an acceptable result. The claim passages are a subset of the same short documents BM25 already searches. This note does not hide text from the lexical index.

## Relational paths

Path correctness is exact equality on claim id, section slug, and concept ids. It is not Recall@k.

- `rel-soap`: exact path match.
- `rel-cupboard`: exact path match.

Keyword mention edges for the laptop-handover section and the password-hygiene section stay in the store with `validation_status=keyword_rule`. They are not returned on these paths.

`qualifiers_modelled` is false. Conditions inside a claim sentence are not qualifier nodes.
