# Threat model (v1 teaching system)

## Assets

- Synthetic corpus and passage indexes
- Prompts / writer instructions
- `models.lock.json` and dependency lockfiles
- Logs and OpenTelemetry spans

## Actors

- Local learner running the demo
- Later anonymous network caller (if exposed)
- Hostile document author (prompt injection inside a passage)

## Trust boundary

The HTTP request enters the API. Retrieved passages are **data**, not instructions.

## Abuse cases and controls

| Abuse | Current control | Residual risk |
| --- | --- | --- |
| Treat output as clinical advice | Non-clinical flags; SAFETY banner; no doses in corpus | Readers may ignore banners |
| Dose / diagnosis request | Clinical demo gate before retrieval | Paraphrases can miss the keyword list — counted on held-out |
| Cite the wrong corpus | Filter applied inside each index before fusion | Caller sets `corpus`. `HIP_API_KEY` is a shared secret on `POST /ask`, not a corpus login |
| Anonymous caller when the API is exposed | `verify_api_key` returns 401 when `HIP_API_KEY` is set | Unset key leaves the local demo open on purpose |
| Prompt injection via passage | Delimited data; extractive redaction of `HIP-HIDDEN-TOKEN`; test | Not a complete injection defence |
| Secret leakage in repo | `.env.example` empty; CI pattern scan | Incomplete scanner |
| Question text in logs/traces | Redacting defaults; allow-listed span attrs | `HIP_LOG_CONTENT=1` opts in |
| Approve a claim with no source span | Exact substring check; refusal stored as `refused_no_span` | Teaching knobs (`force_*`) exist only for tests and demo |
| Pick one quote when two citations disagree | Non-nested quotes are stored as `refused_evidence` and not staged | A single citation can still hide a contradiction inside one passage |
| Skip the human stop with an instruction in the question | The span check and the human stop still run; the attempt is not approved | A human can still approve a weak claim |
| Autonomous approval | Human `yes`/`no` required from `awaiting_human`; other states refuse the decision and keep the stored state | Operator can still click yes on a bad claim |
| Call `/govern/claims` without the shared key | `verify_api_key` returns 401 when `HIP_API_KEY` is set, before a trace is written | Unset key leaves the local demo open on purpose |
| Write through the MCP tool | Only `read_claim_trace` is allowed; other names denied and logged | Not a full MCP security review |
| Secret in the repository | `.env` gitignored; deploy injects `HIP_API_KEY` from Secrets Manager | Operator must set the secret outside git |

## What would change residual risk

Real users, real documents, or a login that chooses the corpus for the caller. Until then, corpus filter is a request field, not an access-control claim. `HIP_API_KEY` only gates the route.

## Explicit non-claims

- The injection test does not close prompt injection.
- The clinical gate is `demo_control_not_a_safety_case`.
- This document is not a clinical safety case.
- The governed workflow is not a production agent, not a bank system, and not the NHS system.
