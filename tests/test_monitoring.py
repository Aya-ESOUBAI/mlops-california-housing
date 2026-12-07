import json
from types import SimpleNamespace

import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sklearn.dummy import DummyRegressor

import src.serving.app as app_module
from src.monitoring.metrics import Histogram, MetricsRegistry

FEATURE_COLUMNS = app_module.FEATURE_COLUMNS
VALID_INPUT = {
    "MedInc": 8.3252,
    "HouseAge": 41,
    "AveRooms": 6.984127,
    "AveBedrms": 1.023809,
    "Population": 322,
    "AveOccup": 2.555556,
    "Latitude": 37.88,
    "Longitude": -122.23,
}


@pytest.fixture()
def client(monkeypatch):
    """Client sans événement de démarrage, avec un faux modèle et des métriques vierges."""
    frame = pd.DataFrame([[1.0] * 8, [2.0] * 8], columns=FEATURE_COLUMNS)
    model = DummyRegressor(strategy="mean").fit(frame, [1.0, 2.0])
    fake = SimpleNamespace(name="demo", version="7", alias="production", model=model)
    monkeypatch.setattr(app_module, "_loaded_model", fake)
    monkeypatch.setattr(app_module, "METRICS", MetricsRegistry())
    return TestClient(app_module.app)


def test_histogram_is_cumulative():
    histogram = Histogram((1.0, 2.0))
    for value in (0.5, 1.5, 3.0):
        histogram.observe(value)
    lines = histogram.render("demo")
    assert 'demo_bucket{le="1.0"} 1' in lines
    assert 'demo_bucket{le="2.0"} 2' in lines
    assert 'demo_bucket{le="+Inf"} 3' in lines
    assert "demo_count 3" in lines


def test_validation_errors_are_counted(client):
    assert client.post("/predict", json={"MedInc": 8.3}).status_code == 422
    text = client.get("/metrics").text
    assert 'housing_http_requests_total{method="POST",path="/predict",status="422"} 1' in text
    assert 'housing_input_missing_values_total{feature="HouseAge"} 1' in text
    assert 'housing_input_missing_values_total{feature="MedInc"}' not in text


def test_prediction_is_logged_and_measured(client, tmp_path):
    response = client.post("/predict", json=VALID_INPUT)
    assert response.status_code == 200
    body = response.json()

    lines = (tmp_path / "predictions.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    record = json.loads(lines[0])
    assert record["prediction_id"] == body["prediction_id"]
    assert record["model_version"] == "7"
    assert record["features"]["MedInc"] == pytest.approx(8.3252)
    assert record["prediction"] == pytest.approx(body["prediction"])
    assert record["timestamp"] and record["latency_ms"] >= 0

    text = client.get("/metrics").text
    assert 'housing_http_requests_total{method="POST",path="/predict",status="200"} 1' in text
    assert "housing_prediction_value_count 1" in text
    assert 'housing_input_feature_count{feature="MedInc"} 1' in text
    assert 'housing_http_request_duration_seconds_count{path="/predict"} 1' in text
    assert 'housing_model_info{model_version="7",alias="production"} 1' in text


def test_log_failure_does_not_break_prediction(client, tmp_path, monkeypatch):
    blocker = tmp_path / "not-a-directory"
    blocker.write_text("x", encoding="utf-8")
    monkeypatch.setenv("PREDICTION_LOG_PATH", str(blocker / "predictions.jsonl"))
    response = client.post("/predict", json=VALID_INPUT)
    assert response.status_code == 200
    assert "housing_prediction_log_errors_total 1" in client.get("/metrics").text


def test_metrics_endpoint_does_not_count_itself(client):
    client.get("/metrics")
    client.get("/health")
    text = client.get("/metrics").text
    assert 'path="/metrics"' not in text
    assert 'housing_http_requests_total{method="GET",path="/health",status="200"} 1' in text
