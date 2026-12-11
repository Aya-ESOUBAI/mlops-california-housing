from unittest.mock import patch

import pytest
from mlflow.exceptions import MlflowException
from mlflow.tracking import MlflowClient

from src.registry.model_registry import production_reference_mae


def test_returns_none_when_registered_model_is_absent(tmp_path):
    uri = f"sqlite:///{tmp_path / 'mlflow.db'}"
    assert production_reference_mae(uri, "absent-model", tmp_path) is None


def test_returns_none_when_production_alias_is_absent(tmp_path):
    uri = f"sqlite:///{tmp_path / 'mlflow.db'}"
    MlflowClient(tracking_uri=uri, registry_uri=uri).create_registered_model("m")
    assert production_reference_mae(uri, "m", tmp_path) is None


def test_other_mlflow_errors_are_not_swallowed(tmp_path):
    with patch("src.registry.model_registry.MlflowClient") as client_cls:
        client_cls.return_value.get_model_version_by_alias.side_effect = MlflowException(
            "connection refused"
        )
        with pytest.raises(MlflowException):
            production_reference_mae("sqlite:///x.db", "m", tmp_path)
