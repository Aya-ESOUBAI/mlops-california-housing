import logging

from src.monitoring.prediction_log import write_prediction


def test_prediction_log_write_error_is_logged(tmp_path, monkeypatch, caplog):
    blocker = tmp_path / "blocker"
    blocker.write_text("not a directory", encoding="utf-8")
    monkeypatch.setenv("PREDICTION_LOG_PATH", str(blocker / "predictions.jsonl"))
    with caplog.at_level(logging.ERROR, logger="src.monitoring.prediction_log"):
        logged = write_prediction(
            prediction_id="p1",
            model_version="1",
            model_alias="production",
            features={"MedInc": 1.0},
            prediction=1.0,
            latency_ms=1.0,
        )
    assert logged is False
    assert "Cannot write prediction log" in caplog.text
