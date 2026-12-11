import json
import uuid

import pytest
from fastapi.testclient import TestClient

from src.serving.app import app

client = TestClient(app)


@pytest.fixture
def logs(tmp_path, monkeypatch):
    prediction_log = tmp_path / "predictions.jsonl"
    feedback_log = tmp_path / "feedback.jsonl"
    monkeypatch.setenv("PREDICTION_LOG_PATH", str(prediction_log))
    monkeypatch.setenv("FEEDBACK_LOG_PATH", str(feedback_log))
    return prediction_log, feedback_log


def add_prediction(path):
    prediction_id = str(uuid.uuid4())
    record = {"prediction_id": prediction_id, "model_version": "1", "prediction": 2.0}
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record) + "\n")
    return prediction_id


def test_feedback_is_recorded(logs):
    prediction_log, feedback_log = logs
    prediction_id = add_prediction(prediction_log)
    response = client.post("/feedback", json={"prediction_id": prediction_id, "actual_value": 2.5})
    assert response.status_code == 201
    assert response.json() == {"status": "recorded", "prediction_id": prediction_id}
    lines = feedback_log.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    record = json.loads(lines[0])
    assert record["prediction_id"] == prediction_id
    assert record["actual_value"] == 2.5
    assert "timestamp" in record


def test_feedback_unknown_prediction_returns_404(logs):
    _, feedback_log = logs
    response = client.post("/feedback", json={"prediction_id": str(uuid.uuid4()), "actual_value": 2.0})
    assert response.status_code == 404
    assert not feedback_log.exists()


def test_feedback_duplicate_returns_409(logs):
    prediction_log, feedback_log = logs
    prediction_id = add_prediction(prediction_log)
    payload = {"prediction_id": prediction_id, "actual_value": 2.0}
    assert client.post("/feedback", json=payload).status_code == 201
    assert client.post("/feedback", json=payload).status_code == 409
    assert len(feedback_log.read_text(encoding="utf-8").splitlines()) == 1


@pytest.mark.parametrize(
    "payload",
    [
        {"prediction_id": "not-a-uuid", "actual_value": 2.0},
        {"prediction_id": str(uuid.uuid4()), "actual_value": 0},
        {"prediction_id": str(uuid.uuid4()), "actual_value": -1.0},
        {"prediction_id": str(uuid.uuid4()), "actual_value": 50.5},
        {"prediction_id": str(uuid.uuid4()), "actual_value": "2.0"},
        {"prediction_id": str(uuid.uuid4())},
        {"actual_value": 2.0},
        {"prediction_id": str(uuid.uuid4()), "actual_value": 2.0, "extra": 1},
    ],
)
def test_feedback_invalid_payload_returns_422(logs, payload):
    _, feedback_log = logs
    response = client.post("/feedback", json=payload)
    assert response.status_code == 422
    assert not feedback_log.exists()


def test_feedback_storage_failure_returns_503(tmp_path, monkeypatch):
    prediction_log = tmp_path / "predictions.jsonl"
    blocker = tmp_path / "blocker"
    blocker.write_text("not a directory", encoding="utf-8")
    monkeypatch.setenv("PREDICTION_LOG_PATH", str(prediction_log))
    monkeypatch.setenv("FEEDBACK_LOG_PATH", str(blocker / "feedback.jsonl"))
    prediction_id = add_prediction(prediction_log)
    response = client.post("/feedback", json={"prediction_id": prediction_id, "actual_value": 2.0})
    assert response.status_code == 503
