import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import mlflow
import mlflow.pyfunc
from mlflow import MlflowClient
from mlflow.exceptions import MlflowException

from src.registry.mlflow_paths import resolve_model_artifact_path, resolve_tracking_uri


PROJECT_ROOT = Path(__file__).resolve().parents[2]


@dataclass
class LoadedModel:
    model: Any
    name: str
    version: str
    alias: str
    run_id: str
    source: str
    metrics: dict
    tags: dict


def load_registered_model(tracking_uri: str | None = None, name: str | None = None,
                          preferred_alias: str | None = None) -> LoadedModel:
    uri = tracking_uri or os.getenv("MLFLOW_TRACKING_URI", "sqlite:///mlflow.db")
    uri = resolve_tracking_uri(uri, PROJECT_ROOT)
    model_name = name or os.getenv("MLFLOW_MODEL_NAME", "california-housing")
    alias = preferred_alias or os.getenv("MLFLOW_MODEL_ALIAS", "production")
    mlflow.set_tracking_uri(uri)
    client = MlflowClient(tracking_uri=uri)
    aliases = [alias]
    aliases.extend(candidate for candidate in ("staging", "candidate") if candidate != alias)

    failures: list[str] = []
    last_error: Exception | None = None
    for candidate_alias in aliases:
        try:
            version = client.get_model_version_by_alias(model_name, candidate_alias)
        except MlflowException as exc:
            last_error = exc
            failures.append(f"{candidate_alias}: alias unavailable ({exc})")
            continue

        if version.tags.get("gate_decision") != "ACCEPT":
            failures.append(f"{candidate_alias}: version {version.version} is not ACCEPT")
            continue

        try:
            run = client.get_run(version.run_id)
            model_path = resolve_model_artifact_path(client, version.run_id, PROJECT_ROOT)
            model = mlflow.pyfunc.load_model(str(model_path))
        except (MlflowException, OSError, ValueError, ImportError) as exc:
            last_error = exc
            failures.append(
                f"{candidate_alias}: version {version.version} artifacts are unavailable "
                f"({type(exc).__name__}: {exc})"
            )
            continue

        return LoadedModel(
            model=model,
            name=model_name,
            version=str(version.version),
            alias=candidate_alias,
            run_id=str(version.run_id),
            source=str(version.source),
            metrics={key: float(value) for key, value in run.data.metrics.items()},
            tags=dict(version.tags),
        )

    message = f"Registered model {model_name} has no loadable alias: {'; '.join(failures)}"
    raise RuntimeError(message) from last_error
