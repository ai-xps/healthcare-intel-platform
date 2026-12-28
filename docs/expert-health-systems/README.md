# Expert Health Systems — HIP pointer

This repository is the evidence-retrieval service for the synthetic Expert Health Systems teaching slice. It is not a new EHS application.

Canonical programme folder: [ai-engineering-bridge `programmes/expert-health-systems`](https://github.com/ai-xps/ai-engineering-bridge/tree/main/programmes/expert-health-systems).

## Role in the first slice

- `POST /retrieve` is the citation contract for G2.
- `POST /ask` is the abstention comparator. The SYN-042 review question abstains with `weak_support`.
- `/retrieve` does not apply `/ask` weak-support floors. Citations from `/retrieve` are not an `/ask` answer.
- Claim C-17 is contradicted by the ACS overview sentence that chest pain is a finding, not an ACS descendant.
- The teaching Bayesian sidecar stays optional and does not decide the rule outcome.

G2 code has not started. Teaching only. Not clinically validated.
