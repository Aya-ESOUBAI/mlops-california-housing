import os
import math
import uuid

import mlflow
import mlflow.sklearn
import pandas as pd
import pytest
from mlflow import MlflowClient
from sklearn.dummy import DummyRegressor
from fastapi.testclient import TestClient

from src.serving.app import HousingFeatures, app
from src.serving.model_loader import load_registered_model


FEATURE_COLUMNS = [
    "MedInc", "HouseAge", "AveRooms", "AveBedrms",
    "Population", "AveOccup", "Latitude", "Longitude",
]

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


@pytest.fixture(scope="module", autouse=True)
def isolated_model_registry(tmp_path_factory):
    registry_root = tmp_path_factory.mktemp("api-mlflow")
    tracking_uri = f"sqlite:///{(registry_root / 'mlflow.db').as_posix()}"
    model_name = "api-test-model"
    old_environment = {
        key: os.environ.get(key)
        for key in ("MLFLOW_TRACKING_URI", "MLFLOW_MODEL_NAME", "MLFLOW_MODEL_ALIAS")
    }

    os.environ["MLFLOW_TRACKING_URI"] = tracking_uri
    os.environ["MLFLOW_MODEL_NAME"] = model_name
    os.environ["MLFLOW_MODEL_ALIAS"] = "production"
    mlflow.set_tracking_uri(tracking_uri)
    client = MlflowClient(tracking_uri=tracking_uri)
    experiment_id = client.create_experiment(
        "api-tests",
        artifact_location=(registry_root / "artifacts").as_uri(),
    )
    mlflow.set_experiment(experiment_id=experiment_id)
    features = pd.DataFrame([[1.0] * len(FEATURE_COLUMNS), [2.0] * len(FEATURE_COLUMNS)],
                            columns=FEATURE_COLUMNS)
    model = DummyRegressor(strategy="mean").fit(features, [1.0, 2.0])
    with mlflow.start_run() as run:
        mlflow.sklearn.log_model(model, "model")

    client.create_registered_model(model_name)
    version = client.create_model_version(
        model_name,
        f"runs:/{run.info.run_id}/model",
        run_id=run.info.run_id,
    )
    client.set_model_version_tag(model_name, version.version, "gate_decision", "ACCEPT")
    for alias in ("candidate", "staging", "production"):
        client.set_registered_model_alias(model_name, alias, version.version)

    try:
        yield
    finally:
        for key, value in old_environment.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        mlflow.set_tracking_uri(old_environment["MLFLOW_TRACKING_URI"] or "sqlite:///mlflow.db")


def client() -> TestClient:
    return TestClient(app)


def test_health_ready():
    with client() as test_client:
        response = test_client.get("/health")
        assert response.status_code == 200
        assert response.json()["model_loaded"] is True


def test_predict_valid_and_identifiers():
    with client() as test_client:
        response = test_client.post("/predict", json=VALID_INPUT)
        assert response.status_code == 200
        body = response.json()
        assert math.isfinite(body["prediction"])
        assert body["unit"] == "hundreds_of_thousands_of_USD"
        assert body["model_version"]
        uuid.UUID(body["prediction_id"])


def test_prediction_matches_registered_model():
    features = HousingFeatures.model_validate(VALID_INPUT)
    loaded = load_registered_model(preferred_alias="candidate")
    expected = float(loaded.model.predict(features.frame())[0])
    with client() as test_client:
        response = test_client.post("/predict", json=VALID_INPUT)
        assert response.status_code == 200
        observed = response.json()["prediction"]
        assert abs(observed - expected) < 1e-6


def test_missing_field_returns_422():
    invalid = dict(VALID_INPUT)
    del invalid["Longitude"]
    with client() as test_client:
        assert test_client.post("/predict", json=invalid).status_code == 422


def test_invalid_type_returns_422():
    invalid = dict(VALID_INPUT)
    invalid["MedInc"] = "high"
    with client() as test_client:
        assert test_client.post("/predict", json=invalid).status_code == 422


def test_out_of_bounds_returns_422():
    invalid = dict(VALID_INPUT)
    invalid["Latitude"] = 91
    with client() as test_client:
        assert test_client.post("/predict", json=invalid).status_code == 422


def test_nan_and_infinity_return_422():
    for field, value in (("MedInc", float("nan")), ("Longitude", float("inf"))):
        invalid = dict(VALID_INPUT)
        invalid[field] = value
        with pytest.raises(ValueError):
            HousingFeatures.model_validate(invalid)


def test_model_info():
    with client() as test_client:
        response = test_client.get("/model-info")
        assert response.status_code == 200
        body = response.json()
        assert body["name"]
        assert body["active_version"]
        assert body["active_alias"]
        assert body["run_id"]
        assert body["quality_gate_decision"] == "ACCEPT"


def test_metrics_prometheus_format():
    with client() as test_client:
        response = test_client.get("/metrics")
        assert response.status_code == 200
        assert "housing_model_loaded" in response.text
        assert "housing_prediction_requests_total" in response.text
