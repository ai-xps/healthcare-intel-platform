# Evidence-support network on synthetic draws

Teaching sample drawn from the same CPDs that the model uses. This is an implementation check, not a deployment effect, and not a calibration study on patients or staff.

Draws: 400. Seed: 11. Engine: `enumerated_joint_v1`.

The label is the sampled `EvidenceSupport` state. The model sees the other five variables and does not see the label. The baseline predicts the marginal prior on every row.

| Predictor | Brier | Log loss |
| --- | ---: | ---: |
| Network | 0.405 | 0.711 |
| Marginal prior | 0.584 | 0.976 |

Marginal prior on EvidenceSupport: weak 0.543, moderate 0.180, strong 0.277.

Assumption: every probability in the joint was elicited for this teaching model. None was estimated from observations. Beating the prior on these draws shows that inference uses the conditional tables. It does not show that the tables match any real evidence process.

A knowledge-graph edge is not one of these arrows. `ask` attaches this posterior only when `include_bayesian` and `HIP_ENABLE_BAYESIAN` are both true, and the posterior does not choose the quote.
