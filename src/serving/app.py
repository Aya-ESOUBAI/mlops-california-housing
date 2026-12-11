import math
import threading
import time
import uuid
from datetime import datetime, timezone
from typing import Any

import pandas as pd
from fastapi import FastAPI, HTTPException, Request
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, ConfigDict, StrictFloat, StrictInt, field_validator

from src.monitoring.feedback_log import record_feedback
from src.monitoring.metrics import MetricsRegistry
from src.monitoring.prediction_log import write_prediction
from src.serving.model_loader import load_registered_model


FEATURE_COLUMNS = [
    "MedInc", "HouseAge", "AveRooms", "AveBedrms",
    "Population", "AveOccup", "Latitude", "Longitude",
]
BOUNDS = {
    "MedInc": (0.0, 30.0),
    "HouseAge": (0.0, 100.0),
    "AveRooms": (0.0, 500.0),
    "AveBedrms": (0.0, 50.0),
    "Population": (0.0, 100000.0),
    "AveOccup": (0.0, 5000.0),
    "Latitude": (-90.0, 90.0),
    "Longitude": (-180.0, 180.0),
}
Numeric = StrictInt | StrictFloat


class HousingFeatures(BaseModel):
    model_config = ConfigDict(extra="forbid")

    MedInc: Numeric
    HouseAge: Numeric
    AveRooms: Numeric
    AveBedrms: Numeric
    Population: Numeric
    AveOccup: Numeric
    Latitude: Numeric
    Longitude: Numeric

    @field_validator(*FEATURE_COLUMNS)
    @classmethod
    def validate_number_and_bounds(cls, value: Numeric, info: Any) -> Numeric:
        number = float(value)
        if not math.isfinite(number):
            raise ValueError("Value must be finite")
        minimum, maximum = BOUNDS[info.field_name]
        if number < minimum or number > maximum:
            raise ValueError(f"Value must be between {minimum} and {maximum}")
        return value

    def frame(self) -> pd.DataFrame:
        return pd.DataFrame(
            [[float(getattr(self, name)) for name in FEATURE_COLUMNS]],
            columns=FEATURE_COLUMNS,
        )


FEEDBACK_MAX_VALUE = 50.0  # 5 M$, en centaines de milliers de dollars


class FeedbackRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    prediction_id: str
    actual_value: Numeric

    @field_validator("prediction_id")
    @classmethod
    def validate_prediction_id(cls, value: str) -> str:
        try:
            return str(uuid.UUID(value))
        except ValueError as exc:
            raise ValueError("prediction_id must be a valid UUID") from exc

    @field_validator("actual_value")
    @classmethod
    def validate_actual_value(cls, value: Numeric) -> Numeric:
        number = float(value)
        if not math.isfinite(number) or number <= 0 or number > FEEDBACK_MAX_VALUE:
            raise ValueError(f"actual_value must be greater than 0 and at most {FEEDBACK_MAX_VALUE}")
        return value


app = FastAPI(
    title="California Housing Prediction API",
    version="2.0.0",
    description="MLOps API serving a real MLflow-registered California housing model.",
)

_loaded_model = None
_load_error: str | None = None
_prediction_requests = 0
_prediction_errors = 0
_feedback_recorded = 0
_lock = threading.Lock()
METRICS = MetricsRegistry()


@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    """Mesure chaque requête (y compris les 422 rejetés avant le handler)."""
    started = time.perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        route = request.scope.get("route")
        path = getattr(route, "path", None) or "other"
        if path != "/metrics":
            METRICS.observe_request(request.method, path, status, time.perf_counter() - started)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    """Compte les champs manquants puis renvoie la réponse 422 standard."""
    for error in exc.errors() if request.url.path == "/predict" else []:
        if error.get("type") == "missing":
            location = error.get("loc") or ()
            feature = str(location[-1]) if location else "body"
            METRICS.observe_missing_input(feature if feature in FEATURE_COLUMNS else "body")
    return await request_validation_exception_handler(request, exc)


@app.on_event("startup")
def startup() -> None:
    global _loaded_model, _load_error
    try:
        _loaded_model = load_registered_model()
        _load_error = None
    except Exception as exc:
        _loaded_model = None
        _load_error = f"{type(exc).__name__}: {exc}"


@app.get("/health")
def health() -> dict:
    if _loaded_model is None:
        raise HTTPException(status_code=503, detail={"status": "not_ready", "error": _load_error})
    return {
        "status": "ready",
        "model_loaded": True,
        "model_name": _loaded_model.name,
        "model_version": _loaded_model.version,
        "alias": _loaded_model.alias,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.post("/predict")
def predict(features: HousingFeatures) -> dict:
    global _prediction_requests, _prediction_errors
    with _lock:
        _prediction_requests += 1
    if _loaded_model is None:
        with _lock:
            _prediction_errors += 1
        raise HTTPException(status_code=503, detail="Model is not loaded")
    inference_started = time.perf_counter()
    try:
        prediction = float(_loaded_model.model.predict(features.frame())[0])
        if not math.isfinite(prediction):
            raise ValueError("Model returned a non-finite prediction")
    except Exception as exc:
        with _lock:
            _prediction_errors += 1
        raise HTTPException(status_code=500, detail=f"Prediction failed: {type(exc).__name__}") from exc
    prediction_id = str(uuid.uuid4())
    inputs = {name: float(getattr(features, name)) for name in FEATURE_COLUMNS}
    METRICS.observe_prediction(prediction, inputs)
    logged = write_prediction(
        prediction_id=prediction_id,
        model_version=_loaded_model.version,
        model_alias=_loaded_model.alias,
        features=inputs,
        prediction=prediction,
        latency_ms=(time.perf_counter() - inference_started) * 1000,
    )
    if not logged:
        METRICS.observe_log_error()
    return {
        "prediction": prediction,
        "unit": "hundreds_of_thousands_of_USD",
        "model_version": _loaded_model.version,
        "prediction_id": prediction_id,
        "disclaimer": "This is an estimated median value for a California housing block group, not an individual property price.",
    }


@app.post("/feedback", status_code=201)
def feedback(payload: FeedbackRequest) -> dict:
    """Enregistre la valeur réelle observée pour un prediction_id déjà émis."""
    global _feedback_recorded
    outcome = record_feedback(payload.prediction_id, float(payload.actual_value))
    if outcome == "unknown_prediction":
        raise HTTPException(status_code=404, detail="Unknown prediction_id")
    if outcome == "duplicate":
        raise HTTPException(status_code=409, detail="Feedback already recorded for this prediction_id")
    if outcome == "storage_error":
        raise HTTPException(status_code=503, detail="Feedback storage unavailable")
    with _lock:
        _feedback_recorded += 1
    return {"status": "recorded", "prediction_id": payload.prediction_id}


@app.get("/model-info")
def model_info() -> dict:
    if _loaded_model is None:
        raise HTTPException(status_code=503, detail="Model is not loaded")
    return {
        "name": _loaded_model.name,
        "active_version": _loaded_model.version,
        "active_alias": _loaded_model.alias,
        "run_id": _loaded_model.run_id,
        "registered_date": _loaded_model.tags.get("registered_date"),
        "training_date": _loaded_model.tags.get("training_date"),
        "metrics": _loaded_model.metrics,
        "quality_gate_decision": _loaded_model.tags.get("gate_decision"),
        "traceability": {
            "source": _loaded_model.source,
            "data_sha256": _loaded_model.tags.get("data_sha256"),
            "git_commit": _loaded_model.tags.get("git_commit"),
            "model_name": _loaded_model.tags.get("model_name"),
            "gate_scenario": _loaded_model.tags.get("gate_scenario"),
        },
    }


@app.get("/metrics", response_class=PlainTextResponse)
def metrics(request: Request) -> str:
    del request
    loaded = 1 if _loaded_model is not None else 0
    model_info = (
        {"model_version": _loaded_model.version, "alias": _loaded_model.alias}
        if _loaded_model is not None
        else None
    )
    return (
        "# HELP housing_model_loaded Whether the registered model is loaded.\n"
        "# TYPE housing_model_loaded gauge\n"
        f"housing_model_loaded {loaded}\n"
        "# HELP housing_prediction_requests_total Number of prediction requests received.\n"
        "# TYPE housing_prediction_requests_total counter\n"
        f"housing_prediction_requests_total {_prediction_requests}\n"
        "# HELP housing_prediction_errors_total Number of prediction errors.\n"
        "# TYPE housing_prediction_errors_total counter\n"
        f"housing_prediction_errors_total {_prediction_errors}\n"
        "# HELP housing_feedback_recorded_total Feedback records stored since startup.\n"
        "# TYPE housing_feedback_recorded_total counter\n"
        f"housing_feedback_recorded_total {_feedback_recorded}\n"
        + METRICS.render(model_info)
    )
