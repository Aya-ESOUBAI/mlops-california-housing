import hashlib
import tempfile
from pathlib import Path

import pandas as pd
import yaml

from src.data.ingest import sha256_file
from src.data.prepare import prepare_data


FEATURE_COLUMNS = [
    "MedInc", "HouseAge", "AveRooms", "AveBedrms",
    "Population", "AveOccup", "Latitude", "Longitude",
]


def test_ingest_checksum():
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "sample.csv"
        path.write_text("value\n1\n", encoding="utf-8")
        digest = sha256_file(path)
        assert len(digest) == 64
        assert digest == hashlib.sha256(path.read_bytes()).hexdigest()


def test_prepare_reproducible_splits_and_target_exclusion():
    frame = pd.DataFrame({
        "MedInc": [i / 10 for i in range(1, 101)],
        "HouseAge": [i % 60 for i in range(100)],
        "AveRooms": [3 + i / 100 for i in range(100)],
        "AveBedrms": [1 + i / 1000 for i in range(100)],
        "Population": [100 + i for i in range(100)],
        "AveOccup": [2 + i / 100 for i in range(100)],
        "Latitude": [34 + i / 100 for i in range(100)],
        "Longitude": [-120 + i / 100 for i in range(100)],
        "MedHouseVal": [1 + i / 100 for i in range(100)],
    })
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        raw_path = root / "raw.csv"
        config_path = root / "params.yaml"
        processed = root / "processed"
        frame.to_csv(raw_path, index=False)
        config_path.write_text(
            yaml.safe_dump({"data": {"random_state": 42, "test_ratio": 0.15, "validation_ratio": 0.15}}),
            encoding="utf-8",
        )
        dimensions = prepare_data(raw_path, processed, config_path)
        assert dimensions == {"train": 70, "validation": 15, "test": 15}
        for name in ("train.csv", "validation.csv", "test.csv"):
            split = pd.read_csv(processed / name)
            assert "MedHouseVal" in split.columns
            assert set(FEATURE_COLUMNS).issubset(split.columns)
