import json
import subprocess
from pathlib import Path
from typing import Iterable

import mlflow
from mlflow.pyfunc import load_model
from mlflow import MlflowClient
from mlflow.exceptions import MlflowException

from src.registry.mlflow_paths import resolve_model_artifact_path, resolve_tracking_uri


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def git_commit(project_root: Path) -> str:
    try:
        return subprocess.run(
            ["git", "-C", str(project_root), "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
    except (subprocess.SubprocessError, FileNotFoundError):
        return "unknown"


def validate_promotion_inputs(gate: dict, comparison: dict, project_root: Path) -> None:
    if gate.get("decision") != "ACCEPT":
        raise ValueError("Promotion refused: quality gate decision is not ACCEPT")
    candidate = comparison.get("candidate")
    if not isinstance(candidate, dict):
        raise ValueError("Promotion refused: candidate metadata is missing")
    if gate.get("run_id") != candidate.get("run_id"):
        raise ValueError("Promotion refused: gate run_id does not match candidate run_id")
    if gate.get("model_name") != candidate.get("model_name"):
        raise ValueError("Promotion refused: gate model_name does not match candidate")
    if gate.get("data_sha256") != comparison.get("data_sha256"):
        raise ValueError("Promotion refused: data hash is inconsistent")
    gate_commit = gate.get("git_commit")
    comparison_commit = comparison.get("git", {}).get("git_commit")
    current_commit = git_commit(project_root)
    if gate_commit != comparison_commit:
        raise ValueError("Promotion refused: comparison and gate Git commits differ")
    if gate_commit != current_commit:
        raise ValueError(
            f"Promotion refused: gate commit {gate_commit} differs from current commit {current_commit}"
        )


def register_candidate(tracking_uri: str, registered_name: str, gate_path: Path,
                       comparison_path: Path, project_root: Path) -> dict:
    tracking_uri = resolve_tracking_uri(tracking_uri, project_root)
    mlflow.set_tracking_uri(tracking_uri)
    client = MlflowClient(tracking_uri=tracking_uri)
    gate = load_json(gate_path)
    comparison = load_json(comparison_path)
    validate_promotion_inputs(gate, comparison, project_root)
    run_id = gate["run_id"]
    source = f"runs:/{run_id}/model"
    try:
        resolve_model_artifact_path(client, run_id, project_root)
    except (MlflowException, OSError) as exc:
        raise ValueError(f"Candidate run {run_id} has no accessible model artifacts: {exc}") from exc

    try:
        client.get_registered_model(registered_name)
    except MlflowException as exc:
        if exc.error_code != "RESOURCE_DOES_NOT_EXIST":
            raise
        client.create_registered_model(
            registered_name,
            description="Real California housing Random Forest model",
        )

    versions: Iterable = client.search_model_versions(f"name='{registered_name}'")
    existing = next(
        (version for version in versions if version.run_id == run_id and version.source == source),
        None,
    )
    version = existing or client.create_model_version(
        name=registered_name,
        source=source,
        run_id=run_id,
    )

    tags = {
        "data_sha256": str(gate["data_sha256"]),
        "git_commit": str(gate["git_commit"]),
        "gate_decision": str(gate["decision"]),
        "gate_scenario": str(gate["scenario"]),
        "model_name": str(gate["model_name"]),
        "mae": str(gate["metrics"]["mae"]),
        "r2": str(gate["metrics"]["r2"]),
    }
    for key, value in tags.items():
        client.set_model_version_tag(registered_name, version.version, key, value)
    client.set_registered_model_alias(registered_name, "candidate", version.version)
    client.set_registered_model_alias(registered_name, "staging", version.version)
    return {
        "name": registered_name,
        "version": version.version,
        "run_id": run_id,
        "source": source,
        "aliases": ["candidate", "staging"],
        "tags": tags,
    }


def promote_alias(tracking_uri: str, registered_name: str, gate_path: Path,
                  comparison_path: Path, project_root: Path, alias: str,
                  smoke_passed: bool = False) -> dict:
    if alias not in {"candidate", "staging", "production"}:
        raise ValueError(f"Unsupported alias: {alias}")
    if alias == "production" and not smoke_passed:
        raise ValueError("Production promotion refused: smoke test has not passed")

    tracking_uri = resolve_tracking_uri(tracking_uri, project_root)
    mlflow.set_tracking_uri(tracking_uri)
    client = MlflowClient(tracking_uri=tracking_uri)
    gate = load_json(gate_path)
    comparison = load_json(comparison_path)
    validate_promotion_inputs(gate, comparison, project_root)
    try:
        version = client.get_model_version_by_alias(registered_name, "candidate")
    except MlflowException as exc:
        raise ValueError("Promotion refused: candidate alias is missing") from exc

    tags = client.get_model_version(registered_name, version.version).tags
    if tags.get("gate_decision") != "ACCEPT":
        raise ValueError("Promotion refused: candidate model is not tagged ACCEPT")
    if version.run_id != gate["run_id"]:
        raise ValueError("Promotion refused: candidate run_id does not match the accepted gate")
    for key in ("data_sha256", "git_commit", "model_name"):
        if tags.get(key) != str(gate[key]):
            raise ValueError(f"Promotion refused: candidate {key} does not match the accepted gate")
    try:
        resolve_model_artifact_path(client, version.run_id, project_root)
    except (MlflowException, OSError) as exc:
        raise ValueError(f"Promotion refused: candidate model artifacts are unavailable: {exc}") from exc
    client.set_registered_model_alias(registered_name, alias, version.version)
    return {
        "name": registered_name,
        "version": version.version,
        "alias": alias,
        "run_id": gate["run_id"],
        "smoke_passed": smoke_passed,
    }


def promote_registered_version(tracking_uri: str, registered_name: str,
                              project_root: Path, alias: str, version_number: str,
                              smoke_passed: bool = False) -> dict:
    if alias not in {"staging", "production"}:
        raise ValueError("An explicit model version can only be promoted to staging or production")
    if alias == "production" and not smoke_passed:
        raise ValueError("Production rollback refused: smoke test has not passed")

    tracking_uri = resolve_tracking_uri(tracking_uri, project_root)
    mlflow.set_tracking_uri(tracking_uri)
    client = MlflowClient(tracking_uri=tracking_uri)
    try:
        version = client.get_model_version(registered_name, str(version_number))
    except MlflowException as exc:
        raise ValueError(f"Model version {version_number} does not exist") from exc

    if version.name != registered_name:
        raise ValueError("Promotion refused: model version belongs to a different registered model")
    if version.status != "READY":
        raise ValueError(f"Promotion refused: model version {version_number} is not READY")
    tags = version.tags
    if tags.get("gate_decision") != "ACCEPT":
        raise ValueError("Promotion refused: model version is not tagged ACCEPT")
    if not all(tags.get(key) for key in ("data_sha256", "git_commit", "model_name")):
        raise ValueError("Promotion refused: model version is missing traceability metadata")

    if alias == "production":
        try:
            staging = client.get_model_version_by_alias(registered_name, "staging")
            production = client.get_model_version_by_alias(registered_name, "production")
        except MlflowException as exc:
            raise ValueError("Production rollback requires existing staging and production aliases") from exc
        if str(staging.version) != str(version.version):
            raise ValueError("Production rollback refused: the requested version has not passed staging")
        if int(version.version) >= int(production.version):
            raise ValueError("Production rollback requires a version older than the active production version")

    try:
        model_path = resolve_model_artifact_path(client, version.run_id, project_root)
        load_model(str(model_path))
    except (MlflowException, OSError, ValueError, ImportError) as exc:
        raise ValueError(
            f"Promotion refused: model version {version_number} artifacts are not loadable: {exc}"
        ) from exc

    client.set_registered_model_alias(registered_name, alias, version.version)
    return {
        "name": registered_name,
        "version": str(version.version),
        "alias": alias,
        "run_id": version.run_id,
        "decision": tags["gate_decision"],
        "smoke_passed": smoke_passed,
        "rollback": alias == "production",
    }


def _is_missing_alias(exc: MlflowException, alias: str) -> bool:
    """Alias absent : MLflow renvoie INVALID_PARAMETER_VALUE, pas RESOURCE_DOES_NOT_EXIST."""
    if exc.error_code == "RESOURCE_DOES_NOT_EXIST":
        return True
    return exc.error_code == "INVALID_PARAMETER_VALUE" and f"alias {alias} not found" in str(exc)


def production_reference_mae(tracking_uri: str, registered_name: str, project_root: Path) -> float | None:
    """MAE de test de la version en production (tag `mae`), ou None s'il n'y en a pas."""
    tracking_uri = resolve_tracking_uri(tracking_uri, project_root)
    client = MlflowClient(tracking_uri=tracking_uri)
    try:
        version = client.get_model_version_by_alias(registered_name, "production")
    except MlflowException as exc:
        if not _is_missing_alias(exc, "production"):
            raise
        return None
    value = version.tags.get("mae")
    if value is None:
        raise ValueError(f"Production version {version.version} has no mae tag")
    return float(value)
