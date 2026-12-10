import json

import pytest
import yaml

from src.gate.quality_gate import evaluate_gate

THRESHOLDS = {
    "max_mae": 0.45,
    "min_r2": 0.70,
    "max_mae_degradation": 0.02,
    "max_subgroup_mae_gap": 0.15,
    "min_test_size": 100,
    "min_subgroup_size": 50,
    "house_age_old_threshold": 30,
}


@pytest.fixture
def gate_files(tmp_path):
    comparison = {
        "candidate": {"run_id": "run-1", "model_name": "random_forest"},
        "test_metrics": {
            "mae": 0.35,
            "r2": 0.78,
            "test_size": 3096,
            "subgroups": {"recent_mae": 0.36, "old_mae": 0.34},
        },
        "data_sha256": "abc",
        "git": {"git_commit": "deadbeef", "git_dirty": False},
    }
    comparison_path = tmp_path / "model_comparison.json"
    comparison_path.write_text(json.dumps(comparison), encoding="utf-8")
    config_path = tmp_path / "params.yaml"
    config_path.write_text(yaml.safe_dump({"quality_gate": THRESHOLDS}), encoding="utf-8")
    return comparison_path, config_path, tmp_path / "gate_decision.json"


def regression_rule(report):
    return next(rule for rule in report["rules"] if rule["name"] == "production_non_regression")


def test_no_production_model_keeps_first_deployment_behaviour(gate_files):
    report = evaluate_gate(*gate_files)
    assert report["decision"] == "ACCEPT"
    rule = regression_rule(report)
    assert rule["passed"] is True
    assert rule["observed"] is None


def test_small_degradation_is_accepted(gate_files):
    report = evaluate_gate(*gate_files, reference_mae=0.34)
    assert report["decision"] == "ACCEPT"
    assert regression_rule(report)["passed"] is True


def test_regression_beyond_threshold_is_rejected(gate_files):
    report = evaluate_gate(*gate_files, reference_mae=0.30)
    assert report["decision"] == "REJECT"
    assert "Rule failed: production_non_regression" in report["reasons"]
    rule = regression_rule(report)
    assert rule["passed"] is False
    assert rule["reference_mae"] == 0.30


def test_better_candidate_is_accepted(gate_files):
    report = evaluate_gate(*gate_files, reference_mae=0.40)
    assert report["decision"] == "ACCEPT"
    assert regression_rule(report)["observed"] < 0
