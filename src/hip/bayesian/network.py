"""Teaching evidence-support network.

The joint has 3 × 2 × 3 × 3 × 3 × 3 = 486 atoms, so posterior queries
enumerate that joint. This is exact for the tables below. It is not a
pgmpy model and not a clinical recommendation.

CPD numbers are elicited teaching priors for fictional evidence features.
They were not estimated from patients, staff, or NHS data. An arrow is a
conditional-dependence assumption. It is not a cause, and it is not a
knowledge-graph relation such as MENTIONS or SUPPORTED_BY.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Any

STATES = {
    "SourceAuthority": ["low", "medium", "high"],
    "TemporalApplicability": ["stale", "current"],
    "ConceptMatchQuality": ["poor", "fair", "good"],
    "IndependentCorroboration": ["none", "some", "strong"],
    "EvidenceConsistency": ["conflicted", "mixed", "aligned"],
    "EvidenceSupport": ["weak", "moderate", "strong"],
}

# Dependence assumptions. Variable names only. No graph relation types.
DEPENDENCE_ASSUMPTIONS = (
    ("SourceAuthority", "EvidenceSupport"),
    ("TemporalApplicability", "EvidenceSupport"),
    ("ConceptMatchQuality", "EvidenceSupport"),
    ("IndependentCorroboration", "EvidenceConsistency"),
    ("EvidenceConsistency", "EvidenceSupport"),
    ("ConceptMatchQuality", "IndependentCorroboration"),
)

# Root priors. Order matches STATES. Each row sums to 1.
_ROOTS: dict[str, list[float]] = {
    "SourceAuthority": [0.25, 0.50, 0.25],
    "TemporalApplicability": [0.20, 0.80],
    "ConceptMatchQuality": [0.30, 0.40, 0.30],
}

# P(IndependentCorroboration | ConceptMatchQuality), rows none/some/strong.
# Assumption: a closer concept match makes a second document more likely
# in this teaching story. That is not a test of statistical independence.
_CORROBORATION: dict[str, list[float]] = {
    "poor": [0.70, 0.25, 0.05],
    "fair": [0.40, 0.45, 0.15],
    "good": [0.15, 0.45, 0.40],
}

# P(EvidenceConsistency | IndependentCorroboration), rows conflicted/mixed/aligned.
_CONSISTENCY: dict[str, list[float]] = {
    "none": [0.45, 0.40, 0.15],
    "some": [0.20, 0.50, 0.30],
    "strong": [0.10, 0.30, 0.60],
}

_ASSUMPTIONS = [
    "CPDs are elicited teaching priors for fictional evidence features, "
    "not estimated from patient data.",
    "Arrows are conditional-dependence assumptions. They are not causes "
    "and not knowledge-graph relations.",
    "Exact inference enumerates the 486-atom joint. There is no second scoring rule.",
    "This is not a clinical recommendation.",
]

_ENGINE = "enumerated_joint_v1"


def _softmax(logits: tuple[float, float, float]) -> list[float]:
    peak = max(logits)
    weights = [math.exp(item - peak) for item in logits]
    total = sum(weights)
    return [item / total for item in weights]


def _support_cpd(authority: str, temporal: str, match: str, consistency: str) -> list[float]:
    """P(EvidenceSupport | those four parents), order weak, moderate, strong.

    Weights are teaching elicitations. Softmax makes each column a probability.
    IndependentCorroboration is not a direct parent. It reaches the target
    only through EvidenceConsistency.
    """
    weak, moderate, strong = 0.2, 0.0, -0.4
    if authority == "high":
        strong += 1.0
        weak -= 0.4
    elif authority == "low":
        weak += 1.0
        strong -= 0.6
    if temporal == "stale":
        weak += 0.8
        strong -= 0.5
    else:
        strong += 0.3
    if match == "good":
        strong += 1.0
        weak -= 0.4
    elif match == "poor":
        weak += 1.2
        strong -= 0.8
    if consistency == "aligned":
        strong += 0.8
        moderate += 0.3
    elif consistency == "conflicted":
        weak += 1.2
        strong -= 0.8
    return _softmax((weak, moderate, strong))


def _index(variable: str, state: str) -> int:
    try:
        return STATES[variable].index(state)
    except ValueError as exc:
        raise ValueError(f"Unknown state {state!r} for {variable}") from exc


def _root_probs(variable: str, scale: tuple[str, str, float] | None) -> list[float]:
    probs = list(_ROOTS[variable])
    if scale is not None and scale[0] == variable:
        probs[_index(variable, scale[1])] *= scale[2]
        total = sum(probs)
        probs = [item / total for item in probs]
    return probs


@dataclass
class EvidenceSupportNetwork:
    """Educational BN over evidence-support features. Not a diagnosis model."""

    name: str = "evidence_support_v1"

    def prior_evidence_support(self) -> dict[str, float]:
        return self.infer({})["posterior"]

    def infer(
        self,
        evidence: dict[str, str],
        *,
        root_scale: tuple[str, str, float] | None = None,
    ) -> dict[str, Any]:
        """Exact P(EvidenceSupport | evidence) by enumerating the joint.

        Missing variables are marginalised. root_scale multiplies one root
        state and renormalises that prior. It is for sensitivity checks.
        Observed evidence still overrides that prior.
        """
        self._check_evidence(evidence)
        if root_scale is not None:
            variable, state, factor = root_scale
            if variable not in _ROOTS:
                raise ValueError(f"{variable} is not a root prior")
            _index(variable, state)
            if factor <= 0:
                raise ValueError("prior scale must be positive")

        mass = {state: 0.0 for state in STATES["EvidenceSupport"]}
        for assignment in self._assignments():
            if any(assignment[key] != value for key, value in evidence.items()):
                continue
            weight = self._joint(assignment, root_scale)
            mass[assignment["EvidenceSupport"]] += weight
        total = sum(mass.values())
        if total <= 0:
            raise ValueError("evidence has probability zero under the teaching CPDs")
        posterior = {state: value / total for state, value in mass.items()}
        mode = max(posterior, key=posterior.get)
        return {
            "variable": "EvidenceSupport",
            "posterior": posterior,
            "mode": mode,
            "evidence": dict(evidence),
            "engine": _ENGINE,
            "assumptions": list(_ASSUMPTIONS),
        }

    def sensitivity(
        self,
        evidence: dict[str, str],
        *,
        flip_key: str = "ConceptMatchQuality",
    ) -> dict[str, Any]:
        """Rerun inference at every state of one variable. Not called by ask."""
        if flip_key not in STATES:
            raise ValueError(f"Unknown variable {flip_key}")
        base = self.infer(evidence)
        variants = []
        for state in STATES[flip_key]:
            altered = dict(evidence)
            altered[flip_key] = state
            variants.append(
                {"state": state, "posterior": self.infer(altered)["posterior"]}
            )
        return {"base": base, "variants": variants, "flipped_variable": flip_key}

    def sensitivity_to_prior(
        self,
        evidence: dict[str, str],
        *,
        variable: str = "SourceAuthority",
        state: str = "high",
        factor: float = 1.5,
    ) -> dict[str, Any]:
        """Compare the posterior before and after scaling one unobserved root state."""
        if variable in evidence:
            raise ValueError("prior sensitivity requires the scaled variable to be unobserved")
        base = self.infer(evidence)["posterior"]
        altered = self.infer(evidence, root_scale=(variable, state, factor))["posterior"]
        return {
            "variable": variable,
            "state": state,
            "factor": factor,
            "base": base,
            "altered": altered,
        }

    def score_synthetic(self, *, n: int = 400, seed: int = 11) -> dict[str, float]:
        """Score inference on draws from this same joint.

        The labels are not clinical outcomes. Beating the marginal prior
        shows that conditioning uses the CPDs. It is not external calibration.
        """
        rng = random.Random(seed)
        prior = self.prior_evidence_support()
        model_brier = prior_brier = model_log = prior_log = 0.0
        for _ in range(n):
            row = self.sample_assignment(rng)
            label = row.pop("EvidenceSupport")
            posterior = self.infer(row)["posterior"]
            model_brier += _brier(posterior, label)
            prior_brier += _brier(prior, label)
            model_log += -math.log(max(posterior[label], 1e-12))
            prior_log += -math.log(max(prior[label], 1e-12))
        return {
            "n": float(n),
            "seed": float(seed),
            "model_brier": model_brier / n,
            "prior_brier": prior_brier / n,
            "model_log_loss": model_log / n,
            "prior_log_loss": prior_log / n,
        }

    def sample_assignment(self, rng: random.Random) -> dict[str, str]:
        authority = _draw(rng, STATES["SourceAuthority"], _ROOTS["SourceAuthority"])
        temporal = _draw(
            rng, STATES["TemporalApplicability"], _ROOTS["TemporalApplicability"]
        )
        match = _draw(rng, STATES["ConceptMatchQuality"], _ROOTS["ConceptMatchQuality"])
        corroboration = _draw(
            rng, STATES["IndependentCorroboration"], _CORROBORATION[match]
        )
        consistency = _draw(
            rng, STATES["EvidenceConsistency"], _CONSISTENCY[corroboration]
        )
        support = _draw(
            rng,
            STATES["EvidenceSupport"],
            _support_cpd(authority, temporal, match, consistency),
        )
        return {
            "SourceAuthority": authority,
            "TemporalApplicability": temporal,
            "ConceptMatchQuality": match,
            "IndependentCorroboration": corroboration,
            "EvidenceConsistency": consistency,
            "EvidenceSupport": support,
        }

    def _check_evidence(self, evidence: dict[str, str]) -> None:
        for key, value in evidence.items():
            if key not in STATES:
                raise ValueError(f"Unknown evidence variable {key}")
            _index(key, value)

    def _assignments(self):
        for authority in STATES["SourceAuthority"]:
            for temporal in STATES["TemporalApplicability"]:
                for match in STATES["ConceptMatchQuality"]:
                    for corroboration in STATES["IndependentCorroboration"]:
                        for consistency in STATES["EvidenceConsistency"]:
                            for support in STATES["EvidenceSupport"]:
                                yield {
                                    "SourceAuthority": authority,
                                    "TemporalApplicability": temporal,
                                    "ConceptMatchQuality": match,
                                    "IndependentCorroboration": corroboration,
                                    "EvidenceConsistency": consistency,
                                    "EvidenceSupport": support,
                                }

    def _joint(
        self,
        assignment: dict[str, str],
        root_scale: tuple[str, str, float] | None,
    ) -> float:
        weight = 1.0
        for variable, probs in _ROOTS.items():
            used = _root_probs(variable, root_scale) if root_scale else probs
            weight *= used[_index(variable, assignment[variable])]
        weight *= _CORROBORATION[assignment["ConceptMatchQuality"]][
            _index("IndependentCorroboration", assignment["IndependentCorroboration"])
        ]
        weight *= _CONSISTENCY[assignment["IndependentCorroboration"]][
            _index("EvidenceConsistency", assignment["EvidenceConsistency"])
        ]
        weight *= _support_cpd(
            assignment["SourceAuthority"],
            assignment["TemporalApplicability"],
            assignment["ConceptMatchQuality"],
            assignment["EvidenceConsistency"],
        )[_index("EvidenceSupport", assignment["EvidenceSupport"])]
        return weight


def _draw(rng: random.Random, states: list[str], probs: list[float]) -> str:
    pick = rng.random()
    cursor = 0.0
    for state, prob in zip(states, probs, strict=True):
        cursor += prob
        if pick <= cursor:
            return state
    return states[-1]


def _brier(posterior: dict[str, float], label: str) -> float:
    return sum(
        (posterior[state] - (1.0 if state == label else 0.0)) ** 2
        for state in STATES["EvidenceSupport"]
    )
