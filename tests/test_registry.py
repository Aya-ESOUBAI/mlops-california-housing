import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from src.registry.model_registry import (
    promote_alias,
    promote_registered_version,
    validate_promotion_inputs,
)
from src.registry.mlflow_paths import resolve_artifact_uri, resolve_tracking_uri


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_relative_tracking_database_uses_project_root(tmp_path):
    uri = resolve_tracking_uri("sqlite:///mlflow.db", tmp_path)

    assert uri == f"sqlite:////{tmp_path.as_posix().lstrip('/')}/mlflow.db"


def test_artifact_uri_rebases_to_current_project_root(tmp_path):
    model_artifact = tmp_path / "mlruns" / "1" / "run-1" / "artifacts"
    model_artifact.mkdir(parents=True)

    resolved = resolve_artifact_uri(
        "/previous/workspace/mlruns/1/run-1/artifacts",
        tmp_path,
    )

    assert resolved == model_artifact.resolve()


def test_reject_reject_gate(tmp_path):
    comparison = {
        "candidate": {"run_id": "run-1", "model_name": "random_forest"},
        "data_sha256": "sha",
        "git": {"git_commit": "commit"},
    }
    gate = {
        "decision": "REJECT",
        "run_id": "run-1",
        "model_name": "random_forest",
        "data_sha256": "sha",
        "git_commit": "commit",
    }
    try:
        validate_promotion_inputs(gate, comparison, tmp_path)
    except ValueError as exc:
        assert "not ACCEPT" in str(exc)
    else:
        raise AssertionError("REJECT promotion must be refused")


def test_promote_accept_without_smoke_is_production_refused(tmp_path):
    gate = tmp_path / "gate.json"
    comparison = tmp_path / "comparison.json"
    gate.write_text(json.dumps({
        "decision": "ACCEPT",
        "run_id": "run-1",
        "model_name": "random_forest",
        "data_sha256": "sha",
        "git_commit": "commit",
    }), encoding="utf-8")
    comparison.write_text(json.dumps({
        "candidate": {"run_id": "run-1", "model_name": "random_forest"},
        "data_sha256": "sha",
        "git": {"git_commit": "commit"},
    }), encoding="utf-8")
    try:
        promote_alias(
            "sqlite:///" + str(tmp_path / "mlflow.db"),
            "test-model",
            gate,
            comparison,
            tmp_path,
            "production",
            smoke_passed=False,
        )
    except ValueError as exc:
        assert "smoke test" in str(exc)
    else:
        raise AssertionError("Production promotion without smoke test must be refused")


def test_rollback_promotes_only_staged_older_accept_version(tmp_path):
    version = SimpleNamespace(
        name="test-model",
        version="2",
        run_id="run-2",
        status="READY",
        tags={
            "gate_decision": "ACCEPT",
            "data_sha256": "a" * 64,
            "git_commit": "b" * 40,
            "model_name": "random_forest",
        },
    )
    with (
        patch("src.registry.model_registry.MlflowClient") as client_class,
        patch("src.registry.model_registry.resolve_model_artifact_path", return_value=tmp_path / "model"),
        patch("src.registry.model_registry.load_model"),
    ):
        client = client_class.return_value
        client.get_model_version.return_value = version
        client.get_model_version_by_alias.side_effect = lambda _, alias: SimpleNamespace(
            version="2" if alias == "staging" else "3"
        )

        result = promote_registered_version(
            "sqlite:///:memory:",
            "test-model",
            tmp_path,
            "production",
            "2",
            smoke_passed=True,
        )

    assert result["version"] == "2"
    assert result["decision"] == "ACCEPT"
    client.set_registered_model_alias.assert_called_once_with("test-model", "production", "2")


def test_rollback_rejects_non_accept_version(tmp_path):
    version = SimpleNamespace(
        name="test-model",
        version="2",
        run_id="run-2",
        status="READY",
        tags={"gate_decision": "REJECT"},
    )
    with patch("src.registry.model_registry.MlflowClient") as client_class:
        client = client_class.return_value
        client.get_model_version.return_value = version

        try:
            promote_registered_version(
                "sqlite:///:memory:",
                "test-model",
                tmp_path,
                "staging",
                "2",
            )
        except ValueError as exc:
            assert "not tagged ACCEPT" in str(exc)
        else:
            raise AssertionError("REJECT versions must not be promoted")

    client.set_registered_model_alias.assert_not_called()
