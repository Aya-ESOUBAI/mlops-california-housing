import json
from pathlib import Path

from src.gate.quality_gate import evaluate_gate


def test_nominal_and_degraded_gate_decisions(tmp_path):
    comparison = {
        "candidate": {"run_id": "run-1", "model_name": "random_forest"},
        "test_metrics": {
            "mae": 0.35,
            "r2": 0.79,
            "test_size": 3096,
            "subgroups": {"recent_mae": 0.36, "old_mae": 0.34},
        },
        "data_sha256": "sha",
        "git": {"git_commit": "abc", "git_dirty": False},
    }
    comparison_path = tmp_path / "comparison.json"
    config_path = tmp_path / "params.yaml"
    nominal_report = tmp_path / "nominal.json"
    degraded_report = tmp_path / "degraded.json"
    comparison_path.write_text(json.dumps(comparison), encoding="utf-8")
    config_path.write_text(
        "quality_gate:\n"
        "  max_mae: 0.45\n"
        "  min_r2: 0.70\n"
        "  max_mae_degradation: 0.02\n"
        "  max_subgroup_mae_gap: 0.15\n"
        "  min_test_size: 100\n"
        "  min_subgroup_size: 50\n",
        encoding="utf-8",
    )
    nominal = evaluate_gate(comparison_path, config_path, nominal_report, "nominal")
    degraded = evaluate_gate(comparison_path, config_path, degraded_report, "degraded")
    assert nominal["decision"] == "ACCEPT"
    assert degraded["decision"] == "REJECT"
