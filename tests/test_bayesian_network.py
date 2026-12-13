"""Specification tests for the teaching evidence network.

The synthetic scores use draws from the same CPDs. They check that
inference conditions on evidence. They are not a clinical calibration study.
"""

import math

import pytest

from hip.bayesian.network import DEPENDENCE_ASSUMPTIONS, STATES, EvidenceSupportNetwork

GRAPH_RELATIONS = {"MENTIONS", "SUPPORTED_BY", "SAME_AS", "HAS_PASSAGE"}


def test_dependence_assumptions_are_not_graph_relations():
    names = {name for edge in DEPENDENCE_ASSUMPTIONS for name in edge}
    assert names.isdisjoint(GRAPH_RELATIONS)
    assert "EvidenceSupport" in names


def test_prior_and_conditionals_are_probabilities():
    network = EvidenceSupportNetwork()
    prior = network.prior_evidence_support()
    assert set(prior) == set(STATES["EvidenceSupport"])
    assert math.isclose(sum(prior.values()), 1.0)
    favourable = network.infer(
        {
            "SourceAuthority": "high",
            "TemporalApplicability": "current",
            "ConceptMatchQuality": "good",
            "IndependentCorroboration": "strong",
            "EvidenceConsistency": "aligned",
        }
    )
    unfavourable = network.infer(
        {
            "SourceAuthority": "low",
            "TemporalApplicability": "stale",
            "ConceptMatchQuality": "poor",
            "IndependentCorroboration": "none",
            "EvidenceConsistency": "conflicted",
        }
    )
    assert favourable["mode"] == "strong"
    assert unfavourable["mode"] == "weak"
    assert favourable["posterior"]["strong"] > prior["strong"]
    assert unfavourable["posterior"]["weak"] > prior["weak"]
    assert favourable["engine"] == "enumerated_joint_v1"


def test_missing_parent_is_marginalised_and_unknown_state_is_rejected():
    network = EvidenceSupportNetwork()
    partial = network.infer({"EvidenceConsistency": "conflicted"})
    assert math.isclose(sum(partial["posterior"].values()), 1.0)
    assert partial["posterior"]["weak"] > network.prior_evidence_support()["weak"]
    with pytest.raises(ValueError, match="Unknown state"):
        network.infer({"ConceptMatchQuality": "excellent"})


def test_sensitivity_moves_the_posterior_and_is_not_part_of_ask():
    network = EvidenceSupportNetwork()
    evidence = {
        "SourceAuthority": "medium",
        "TemporalApplicability": "current",
        "EvidenceConsistency": "mixed",
    }
    report = network.sensitivity(evidence, flip_key="ConceptMatchQuality")
    by_state = {item["state"]: item["posterior"]["strong"] for item in report["variants"]}
    assert by_state["good"] > by_state["poor"]
    unobserved_authority = {
        "TemporalApplicability": "current",
        "EvidenceConsistency": "mixed",
    }
    prior_report = network.sensitivity_to_prior(
        unobserved_authority,
        variable="SourceAuthority",
        state="high",
        factor=3.0,
    )
    assert prior_report["altered"]["strong"] > prior_report["base"]["strong"]


def test_synthetic_score_beats_the_marginal_prior():
    scores = EvidenceSupportNetwork().score_synthetic(n=80, seed=11)
    assert scores["model_brier"] < scores["prior_brier"]
    assert scores["model_log_loss"] < scores["prior_log_loss"]
