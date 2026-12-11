import json

import pytest

from src.monitoring.performance import compute_metrics, join_pairs, main


def write_jsonl(path, records):
    path.write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")


@pytest.fixture
def paths(tmp_path, monkeypatch):
    predictions = tmp_path / "predictions.jsonl"
    feedback = tmp_path / "feedback.jsonl"
    monkeypatch.setenv("PREDICTION_LOG_PATH", str(predictions))
    monkeypatch.setenv("FEEDBACK_LOG_PATH", str(feedback))
    return predictions, feedback, tmp_path / "report.json"


def make_predictions(n, version="1", prefix="p"):
    return [
        {"prediction_id": f"{prefix}{i}", "model_version": version, "prediction": 1.0 + i * 0.1}
        for i in range(n)
    ]


def make_feedback(n, bias=0.0, prefix="p"):
    return [
        {"prediction_id": f"{prefix}{i}", "actual_value": 1.0 + i * 0.1 + bias}
        for i in range(n)
    ]


def test_compute_metrics_known_values():
    metrics = compute_metrics([1, 2, 3], [1, 2, 4])
    assert metrics["n"] == 3
    assert metrics["mae"] == 0.3333
    assert metrics["rmse"] == 0.5774
    assert metrics["r2"] == 0.5
    assert metrics["mean_error"] == 0.3333


def test_compute_metrics_constant_actual_has_no_r2():
    assert compute_metrics([2, 2, 2], [2, 2, 2])["r2"] is None


def test_join_pairs_ignores_unknown_duplicate_and_incomplete_feedback():
    predictions = [{"prediction_id": "a", "model_version": "1", "prediction": 2.0}]
    feedback = [
        {"prediction_id": "a", "actual_value": 2.5},
        {"prediction_id": "a", "actual_value": 9.0},
        {"prediction_id": "unknown", "actual_value": 1.0},
        {"prediction_id": "a"},
    ]
    assert join_pairs(predictions, feedback) == [("1", 2.5, 2.0)]


def test_perfect_predictions_exit_zero(paths):
    predictions, feedback, report = paths
    write_jsonl(predictions, make_predictions(40))
    write_jsonl(feedback, make_feedback(40))
    assert main(["--output", str(report)]) == 0
    data = json.loads(report.read_text(encoding="utf-8"))
    assert data["status"] == "ok"
    assert data["by_model_version"]["1"]["mae"] == 0.0
    assert data["by_model_version"]["1"]["r2"] == 1.0


def test_biased_predictions_raise_alert(paths):
    predictions, feedback, report = paths
    write_jsonl(predictions, make_predictions(40))
    write_jsonl(feedback, make_feedback(40, bias=1.0))
    assert main(["--output", str(report)]) == 1
    data = json.loads(report.read_text(encoding="utf-8"))
    assert data["alert"] is True
    assert data["reasons"]


def test_too_few_pairs_exit_two(paths):
    predictions, feedback, report = paths
    write_jsonl(predictions, make_predictions(5))
    write_jsonl(feedback, make_feedback(5))
    assert main(["--output", str(report)]) == 2
    assert json.loads(report.read_text(encoding="utf-8"))["status"] == "insufficient_data"


def test_last_keeps_only_recent_feedback(paths):
    predictions, feedback, report = paths
    write_jsonl(predictions, make_predictions(80))
    write_jsonl(feedback, make_feedback(40, bias=2.0) + [
        {"prediction_id": f"p{i}", "actual_value": 1.0 + i * 0.1} for i in range(40, 80)
    ])
    assert main(["--output", str(report), "--last", "40"]) == 0
    assert main(["--output", str(report)]) == 1


def test_metrics_are_reported_per_model_version(paths):
    predictions, feedback, report = paths
    write_jsonl(predictions, make_predictions(40, "1", "p") + make_predictions(40, "2", "q"))
    write_jsonl(feedback, make_feedback(40, 0.0, "p") + make_feedback(40, 1.0, "q"))
    assert main(["--output", str(report)]) == 1
    versions = json.loads(report.read_text(encoding="utf-8"))["by_model_version"]
    assert versions["1"]["mae"] == 0.0
    assert versions["2"]["mae"] == 1.0
