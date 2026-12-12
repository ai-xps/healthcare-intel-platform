# Safety contract

This repository is a teaching and portfolio system.

- Documents are original, fictional, and synthetic. Public or synthetic data only.
- No patient records, NHS numbers, dates of birth, or real employer data are present.
- No dosing figures appear in the corpus. Storage rules for medicines may appear; doses do not.
- Every API response carries `clinical_use: false` and `validation: not_clinically_validated`.
- The clinical demo gate is a teaching control. It is not a medical-device safety case.
- Do not use outputs for patient care, prescribing, diagnosis, or triage.
- This is **not** a production agent, **not** a bank system, and **not** the NHS system.
- The governed claim workflow refuses claims without a valid source span, stores that refusal, and requires an explicit human yes before approval. It does not automate investment or clinical decisions.
- The single MCP-shaped tool is read-only. It cannot approve, reject, or write.
- Credentials stay out of the repository. Set `HIP_API_KEY` outside git (for example AWS Secrets Manager).
