from pathlib import Path
from urllib.parse import unquote, urlparse

from mlflow import MlflowClient
from sqlalchemy.engine import make_url


def resolve_tracking_uri(tracking_uri: str, project_root: Path) -> str:
    url = make_url(tracking_uri)
    if url.get_backend_name() != "sqlite" or not url.database or url.database == ":memory:":
        return tracking_uri

    database_path = Path(url.database)
    if not database_path.is_absolute():
        database_path = (project_root / database_path).resolve()
        url = url.set(database=database_path.as_posix())
    return url.render_as_string(hide_password=False)


def resolve_artifact_uri(artifact_uri: str, project_root: Path) -> Path | None:
    parsed = urlparse(artifact_uri)
    if parsed.scheme not in {"", "file"}:
        return None

    raw_path = unquote(parsed.path) if parsed.scheme == "file" else artifact_uri
    artifact_path = Path(raw_path)
    if artifact_path.exists():
        return artifact_path

    for store_name in ("mlruns", "mlartifacts"):
        if store_name in artifact_path.parts:
            relative_path = Path(*artifact_path.parts[artifact_path.parts.index(store_name):])
            rebased_path = (project_root / relative_path).resolve()
            if rebased_path.exists():
                return rebased_path
    return None


def resolve_model_artifact_path(
    client: MlflowClient,
    run_id: str,
    project_root: Path,
) -> Path:
    run = client.get_run(run_id)
    artifact_root = resolve_artifact_uri(run.info.artifact_uri, project_root)
    if artifact_root is not None:
        model_path = artifact_root / "model"
        if (model_path / "MLmodel").is_file():
            return model_path

    downloaded_path = Path(client.download_artifacts(run_id, "model"))
    if not (downloaded_path / "MLmodel").is_file():
        raise FileNotFoundError(
            f"Run {run_id} has no MLflow model artifact at {downloaded_path}"
        )
    return downloaded_path
