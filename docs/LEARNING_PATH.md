# Learning path

Every goal uses four layers and a quality rung.

## Layers

1. **Plain** — picture and reason to care  
2. **Build** — file, test, command  
3. **Trade-off** — what we refused; healthcare vs enterprise  
4. **Interview** — claim, evidence file, limit (`shown in this repo` / `specified, not built`)

## Quality rungs

| Rung | Meaning |
| --- | --- |
| not yet | behaviour missing |
| works | happy-path test passes |
| measured | number on frozen set, with failures |
| defensible | you can say what the number does not mean |

A happy-path test is never marked measured.

## Goals in this release

| Goal | Start here | Command |
| --- | --- | --- |
| Chunking | `docs/ARCHITECTURE.md` + `tests/test_chunking.py` | `pytest tests/test_chunking.py` |
| Lexical retrieval | `tests/test_lexical_worked_example.py` | `pytest tests/test_lexical_worked_example.py` |
| Hybrid / RRF | `tests/test_hybrid.py` | `pytest tests/test_hybrid.py` |
| Corpus filter | same lexical test file | filter assertion |
| Abstention / gate | dose question test | `pytest -k dose` |
| Citations / injection | injection test | `pytest -k injection` |
| Evaluation protocol | `src/hip/evaluate/runner.py` | `python scripts/run_eval.py` |
| API | `tests/test_api.py` | `pytest tests/test_api.py` |
| Tracing redaction | `tests/test_tracing.py` | `pytest tests/test_tracing.py` |
| Graph / BN | `tests/test_graph_paths.py`, `tests/test_bayesian_network.py` | claim paths on retrieve; posterior only when requested |
| Terminology projection | `tests/test_terminology_paths.py` + [clinical-term-kg](https://github.com/ai-xps/clinical-term-kg) | ACS paths beside claims; `python scripts/run_terminology_compare.py` |

## Suggested order

Stop 0 materials → lexical demo → hybrid arithmetic → gate/abstain → eval report → Docker/demo UI → interview notes.
