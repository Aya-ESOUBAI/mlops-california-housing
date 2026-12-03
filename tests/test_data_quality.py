import pandas as pd
import yaml

from src.data.validate import validate_dataset


def test_valid_dataset_passes(tmp_path):
    frame = pd.DataFrame({
        "MedInc": [2.0] * 100,
        "HouseAge": [20.0] * 100,
        "AveRooms": [5.0] * 100,
        "AveBedrms": [1.0] * 100,
        "Population": [500.0] * 100,
        "AveOccup": [3.0] * 100,
        "Latitude": [34.0] * 100,
        "Longitude": [-118.0] * 100,
        "MedHouseVal": [2.0] * 100,
    })
    data_path = tmp_path / "valid.csv"
    report_path = tmp_path / "quality.json"
    config_path = tmp_path / "params.yaml"
    frame.to_csv(data_path, index=False)
    config_path.write_text(yaml.safe_dump({}), encoding="utf-8")
    report = validate_dataset(data_path, config_path, report_path)
    assert report["status"] == "PASS"


def test_corrupted_dataset_fails(tmp_path):
    frame = pd.DataFrame({
        "MedInc": [float("inf")] * 100,
        "HouseAge": [20.0] * 100,
        "AveRooms": [5.0] * 100,
        "AveBedrms": [1.0] * 100,
        "Population": [500.0] * 100,
        "AveOccup": [3.0] * 100,
        "Latitude": [34.0] * 100,
        "Longitude": [-118.0] * 100,
        "MedHouseVal": [2.0] * 100,
    })
    data_path = tmp_path / "corrupt.csv"
    report_path = tmp_path / "quality.json"
    config_path = tmp_path / "params.yaml"
    frame.to_csv(data_path, index=False)
    config_path.write_text(yaml.safe_dump({}), encoding="utf-8")
    report = validate_dataset(data_path, config_path, report_path)
    assert report["status"] == "FAIL"
