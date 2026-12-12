#!/usr/bin/env python3
"""Write the synthetic evidence-network score. Does not refit retrieval floors."""

from __future__ import annotations

from pathlib import Path

from hip.bayesian.network import EvidenceSupportNetwork

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "benchmarks" / "bayesian_synthetic.md"


def main() -> None:
    network = EvidenceSupportNetwork()
    scores = network.score_synthetic(n=400, seed=11)
    prior = network.prior_evidence_support()
    lines = [
        "# Evidence-support network on synthetic draws",
        "",
        "Teaching sample drawn from the same CPDs that the model uses. "
        "This is an implementation check, not a deployment effect, and not "
        "a calibration study on patients or staff.",
        "",
        "Draws: 400. Seed: 11. Engine: `enumerated_joint_v1`.",
        "",
        "The label is the sampled `EvidenceSupport` state. The model sees the "
        "other five variables and does not see the label. The baseline predicts "
        "the marginal prior on every row.",
        "",
        "| Predictor | Brier | Log loss |",
        "| --- | ---: | ---: |",
        (
            f"| Network | {scores['model_brier']:.3f} | "
            f"{scores['model_log_loss']:.3f} |"
        ),
        (
            f"| Marginal prior | {scores['prior_brier']:.3f} | "
            f"{scores['prior_log_loss']:.3f} |"
        ),
        "",
        "Marginal prior on EvidenceSupport: "
        + ", ".join(f"{state} {prior[state]:.3f}" for state in ("weak", "moderate", "strong"))
        + ".",
        "",
        "Assumption: every probability in the joint was elicited for this "
        "teaching model. None was estimated from observations. Beating the "
        "prior on these draws shows that inference uses the conditional tables. "
        "It does not show that the tables match any real evidence process.",
        "",
        "A knowledge-graph edge is not one of these arrows. `ask` attaches "
        "this posterior only when `include_bayesian` and `HIP_ENABLE_BAYESIAN` "
        "are both true, and the posterior does not choose the quote.",
        "",
    ]
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
