import argparse
import hashlib
import json
import logging
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import mlflow
import mlflow.sklearn
import pandas as pd
import yaml
from mlflow import MlflowClient
from mlflow.exceptions import MlflowException
from mlflow.models import infer_signature
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from src.registry.mlflow_paths import resolve_tracking_uri  # noqa: E402


LOGGER = logging.getLogger("training")
FEATURE_COLUMNS = ["MedInc", "HouseAge", "AveRooms", "AveBedrms", "Population", "AveOccup", "Latitude", "Longitude"]
TARGET_COLUMN = "MedHouseVal"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git_identity(project_root: Path) -> dict[str, object]:
    try:
        commit = subprocess.run(["git", "-C", str(project_root), "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
        status = subprocess.run(["git", "-C", str(project_root), "status", "--porcelain"], check=True, capture_output=True, text=True).stdout.strip()
        dirty = bool(status)
    except (subprocess.SubprocessError, FileNotFoundError):
        commit = "unknown"
        dirty = True
    return {"git_commit": commit, "git_dirty": dirty, "git_status": "dirty" if dirty else "clean"}


def subgroup_metrics(frame: pd.DataFrame, predictions, threshold: int) -> dict[str, float]:
    data = frame.copy()
    data["prediction"] = predictions
    data["absolute_error"] = (data[TARGET_COLUMN] - data["prediction"]).abs()
    return {
        "recent_mae": float(data.loc[data["HouseAge"] <= threshold, "absolute_error"].mean()),
        "old_mae": float(data.loc[data["HouseAge"] > threshold, "absolute_error"].mean()),
    }


def build_models(config: dict) -> dict[str, object]:
    random_state = int(config["data"]["random_state"])
    return {
        "linear_regression": LinearRegression(),
        "random_forest": RandomForestRegressor(
            n_estimators=int(config["models"]["random_forest"]["n_estimators"]),
            max_depth=int(config["models"]["random_forest"]["max_depth"]),
            min_samples_leaf=int(config["models"]["random_forest"]["min_samples_leaf"]),
            n_jobs=int(config["models"]["random_forest"]["n_jobs"]),
            random_state=random_state,
        ),
        "gradient_boosting": GradientBoostingRegressor(
            n_estimators=int(config["models"]["gradient_boosting"]["n_estimators"]),
            learning_rate=float(config["models"]["gradient_boosting"]["learning_rate"]),
            max_depth=int(config["models"]["gradient_boosting"]["max_depth"]),
            random_state=random_state,
        ),
    }


def train(
    config_path: Path,
    project_root: Path,
    repeat: int = 1,
    train_path: Path | None = None,
    validation_path: Path | None = None,
) -> dict:
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    random_state = int(config["data"]["random_state"])
    threshold = int(config["quality_gate"]["house_age_old_threshold"])
    train_path = train_path or project_root / "data" / "processed" / "train.csv"
    validation_path = validation_path or project_root / "data" / "processed" / "validation.csv"
    train_frame = pd.read_csv(train_path)
    validation_frame = pd.read_csv(validation_path)
    test_frame = pd.read_csv(project_root / "data" / "processed" / "test.csv")
    raw_path = project_root / "data" / "raw" / "california_housing.csv"

    x_train = train_frame[FEATURE_COLUMNS]
    y_train = train_frame[TARGET_COLUMN]
    x_validation = validation_frame[FEATURE_COLUMNS]
    y_validation = validation_frame[TARGET_COLUMN]
    x_test = test_frame[FEATURE_COLUMNS]
    y_test = test_frame[TARGET_COLUMN]

    tracking_uri = resolve_tracking_uri(config["mlflow"]["tracking_uri"], project_root)
    mlflow.set_tracking_uri(tracking_uri)
    client = MlflowClient(tracking_uri=tracking_uri)
    experiment = client.get_experiment_by_name(config["mlflow"]["experiment_name"])
    if experiment is None:
        artifact_location = Path(config["mlflow"]["artifact_location"])
        if not artifact_location.is_absolute():
            artifact_location = project_root / artifact_location
        try:
            experiment_id = client.create_experiment(
                config["mlflow"]["experiment_name"],
                artifact_location=artifact_location.resolve().as_uri(),
            )
        except MlflowException:
            experiment = client.get_experiment_by_name(config["mlflow"]["experiment_name"])
            if experiment is None:
                raise
            experiment_id = experiment.experiment_id
    else:
        experiment_id = experiment.experiment_id
    mlflow.set_experiment(experiment_id=experiment_id)
    git_info = git_identity(project_root)
    data_sha = sha256_file(raw_path)
    train_data_sha = sha256_file(train_path)
    train_label = (
        train_path.relative_to(project_root).as_posix()
        if train_path.is_relative_to(project_root)
        else train_path.name
    )
    comparison = []

    for model_name, model in build_models(config).items():
        for repetition in range(repeat):
            pipeline = Pipeline([("scaler", StandardScaler()), ("model", model)])
            start = time.perf_counter()
            pipeline.fit(x_train, y_train)
            duration = time.perf_counter() - start
            predictions = pipeline.predict(x_validation)
            mae = float(mean_absolute_error(y_validation, predictions))
            rmse = float(mean_squared_error(y_validation, predictions) ** 0.5)
            r2 = float(r2_score(y_validation, predictions))
            subgroups = subgroup_metrics(validation_frame, predictions, threshold)
            signature = infer_signature(x_train, pipeline.predict(x_train))

            with mlflow.start_run(run_name=f"{model_name}-repeat-{repetition + 1}") as run:
                mlflow.log_param("model_name", model_name)
                mlflow.log_param("random_state", random_state)
                mlflow.log_param("repetition", repetition + 1)
                mlflow.log_params(model.get_params())
                mlflow.log_metric("mae", mae)
                mlflow.log_metric("rmse", rmse)
                mlflow.log_metric("r2", r2)
                mlflow.log_metric("recent_houseage_mae", subgroups["recent_mae"])
                mlflow.log_metric("old_houseage_mae", subgroups["old_mae"])
                mlflow.log_metric("training_duration_seconds", duration)
                mlflow.log_param("data_sha256", data_sha)
                mlflow.log_param("train_data_sha256", train_data_sha)
                mlflow.log_param("train_data_rows", len(train_frame))
                mlflow.log_param("git_commit", str(git_info["git_commit"]))
                mlflow.log_param("git_status", str(git_info["git_status"]))
                mlflow.log_param("git_dirty", str(git_info["git_dirty"]))
                mlflow.sklearn.log_model(pipeline, "model", signature=signature, input_example=x_train.iloc[:5])
                comparison.append({
                    "model_name": model_name,
                    "repetition": repetition + 1,
                    "run_id": run.info.run_id,
                    "mae": mae,
                    "rmse": rmse,
                    "r2": r2,
                    "subgroups": subgroups,
                    "training_duration_seconds": duration,
                    "git_commit": git_info["git_commit"],
                    "git_dirty": git_info["git_dirty"],
                })

    first_runs = [row for row in comparison if row["repetition"] == 1]
    candidate = min(first_runs, key=lambda row: row["mae"])
    candidate_model = build_models(config)[candidate["model_name"]]
    candidate_pipeline = Pipeline([("scaler", StandardScaler()), ("model", candidate_model)])
    candidate_pipeline.fit(x_train, y_train)
    test_predictions = candidate_pipeline.predict(x_test)
    test_metrics = {
        "mae": float(mean_absolute_error(y_test, test_predictions)),
        "rmse": float(mean_squared_error(y_test, test_predictions) ** 0.5),
        "r2": float(r2_score(y_test, test_predictions)),
        "subgroups": subgroup_metrics(test_frame, test_predictions, threshold),
        "test_size": len(test_frame),
    }

    reproducibility = {}
    for model_name in build_models(config):
        repeated = [row for row in comparison if row["model_name"] == model_name]
        if len(repeated) >= 2:
            mae_difference = abs(float(repeated[0]["mae"]) - float(repeated[1]["mae"]))
            r2_difference = abs(float(repeated[0]["r2"]) - float(repeated[1]["r2"]))
            reproducibility[model_name] = {
                "mae_difference": mae_difference,
                "r2_difference": r2_difference,
                "passed": mae_difference <= 1e-10 and r2_difference <= 1e-10,
            }

    return {
        "candidate": candidate,
        "test_metrics": test_metrics,
        "comparisons": comparison,
        "reproducibility": reproducibility,
        "data_sha256": data_sha,
        "train_data": {"path": train_label, "sha256": train_data_sha, "rows": len(train_frame)},
        "validation_rows": len(validation_frame),
        "git": git_info,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def _resolve(path: Path | None, project_root: Path) -> Path | None:
    if path is None:
        return None
    return path if path.is_absolute() else project_root / path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=Path("configs/params.yaml"))
    parser.add_argument("--repeat", type=int, default=2)
    parser.add_argument("--train-data", type=Path, default=None,
                        help="CSV d'entraînement (défaut data/processed/train.csv)")
    parser.add_argument("--validation-data", type=Path, default=None,
                        help="CSV de validation (défaut data/processed/validation.csv)")
    parser.add_argument("--output", type=Path, default=Path("reports/model_comparison.json"))
    args = parser.parse_args()
    project_root = PROJECT_ROOT
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    config_path = args.config if args.config.is_absolute() else project_root / args.config
    result = train(
        config_path,
        project_root,
        args.repeat,
        _resolve(args.train_data, project_root),
        _resolve(args.validation_data, project_root),
    )
    output = _resolve(args.output, project_root)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    LOGGER.info("Candidate: %s - validation MAE=%s", result["candidate"]["model_name"], result["candidate"]["mae"])
    LOGGER.info("Test MAE=%s R2=%s", result["test_metrics"]["mae"], result["test_metrics"]["r2"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
