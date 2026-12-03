import argparse
import logging
from pathlib import Path

import pandas as pd
import yaml
from sklearn.model_selection import train_test_split


LOGGER = logging.getLogger("data.prepare")
TARGET_COLUMN = "MedHouseVal"
FEATURE_COLUMNS = [
    "MedInc",
    "HouseAge",
    "AveRooms",
    "AveBedrms",
    "Population",
    "AveOccup",
    "Latitude",
    "Longitude",
]


def prepare_data(raw_path: Path, processed_dir: Path, config_path: Path) -> dict[str, int]:
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    random_state = int(config["data"]["random_state"])
    test_ratio = float(config["data"]["test_ratio"])
    validation_ratio = float(config["data"]["validation_ratio"])

    frame = pd.read_csv(raw_path)
    missing_features = [column for column in FEATURE_COLUMNS if column not in frame.columns]
    if missing_features or TARGET_COLUMN not in frame.columns:
        raise ValueError("Raw dataset does not contain the expected features and target")
    if TARGET_COLUMN in missing_features:
        raise ValueError("Target must not be included in feature selection")

    test_size = int(round(len(frame) * test_ratio))
    train_frame, test_frame = train_test_split(
        frame,
        test_size=test_size,
        random_state=random_state,
    )
    validation_size = int(round(len(frame) * validation_ratio))
    train_frame, validation_frame = train_test_split(
        train_frame,
        test_size=validation_size,
        random_state=random_state,
    )

    processed_dir.mkdir(parents=True, exist_ok=True)
    train_frame.to_csv(processed_dir / "train.csv", index=False)
    validation_frame.to_csv(processed_dir / "validation.csv", index=False)
    test_frame.to_csv(processed_dir / "test.csv", index=False)

    dimensions = {
        "train": len(train_frame),
        "validation": len(validation_frame),
        "test": len(test_frame),
    }
    LOGGER.info("Prepared data splits: %s", dimensions)
    return dimensions


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", type=Path, default=Path("data/raw/california_housing.csv"))
    parser.add_argument("--processed", type=Path, default=Path("data/processed"))
    parser.add_argument("--config", type=Path, default=Path("configs/params.yaml"))
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    prepare_data(args.raw, args.processed, args.config)


if __name__ == "__main__":
    main()
