import argparse
import hashlib
import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd


LOGGER = logging.getLogger("data.validate")
FEATURE_COLUMNS = ["MedInc", "HouseAge", "AveRooms", "AveBedrms", "Population", "AveOccup", "Latitude", "Longitude"]
TARGET_COLUMN = "MedHouseVal"
EXPECTED_COLUMNS = FEATURE_COLUMNS + [TARGET_COLUMN]


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_dataset(data_path: Path, config_path: Path, report_path: Path) -> dict:
    del config_path
    frame = pd.read_csv(data_path)
    errors: list[str] = []
    warnings: list[str] = []
    checks: dict[str, object] = {}

    missing = [column for column in EXPECTED_COLUMNS if column not in frame.columns]
    extra = [column for column in frame.columns if column not in EXPECTED_COLUMNS]
    if missing:
        errors.append("Missing required columns: " + ", ".join(missing))
    if extra:
        warnings.append("Unexpected extra columns: " + ", ".join(extra))
    checks["columns"] = {"missing": missing, "extra": extra, "status": "PASS" if not missing else "FAIL"}

    numeric_status = "PASS"
    for column in EXPECTED_COLUMNS:
        if column in frame.columns and not pd.api.types.is_numeric_dtype(frame[column]):
            errors.append("Column is not numeric: " + column)
            numeric_status = "FAIL"
    checks["numeric_types"] = {"status": numeric_status}

    if len(frame) < 100:
        errors.append("Dataset is too small: " + str(len(frame)) + " observations")
    if len(frame) != 20640:
        warnings.append("Observation count differs from the canonical 20640: " + str(len(frame)))
    checks["observation_count"] = {"count": len(frame), "status": "PASS" if len(frame) >= 100 else "FAIL"}

    missing_columns = [column for column in frame.columns if frame[column].isna().any()]
    if missing_columns:
        errors.append("Missing values found: " + ", ".join(missing_columns))
    checks["missing_values"] = {"columns": missing_columns, "status": "PASS" if not missing_columns else "FAIL"}

    infinite_status = "PASS"
    for column in EXPECTED_COLUMNS:
        if column in frame.columns and np.isinf(frame[column].astype(float)).any():
            errors.append("Infinite values found in " + column)
            infinite_status = "FAIL"
    checks["infinite_values"] = {"status": infinite_status}

    bounds = {
        "MedInc": (0, 30),
        "HouseAge": (0, 100),
        "AveRooms": (0, 500),
        "AveBedrms": (0, 50),
        "Population": (0, 100000),
        "AveOccup": (0, 5000),
        "Latitude": (-90, 90),
        "Longitude": (-180, 180),
        "MedHouseVal": (0, 5.1),
    }
    out_of_bounds: dict[str, int] = {}
    for column, (minimum, maximum) in bounds.items():
        if column not in frame.columns:
            continue
        count = int(((frame[column] < minimum) | (frame[column] > maximum)).sum())
        if count:
            out_of_bounds[column] = count
            errors.append(str(count) + " out-of-bound values in " + column)
    checks["business_bounds"] = {"out_of_bounds": out_of_bounds, "status": "PASS" if not out_of_bounds else "FAIL"}

    duplicate_count = int(frame.duplicated().sum())
    if duplicate_count:
        warnings.append("Duplicate rows found: " + str(duplicate_count))
    checks["duplicates"] = {"count": duplicate_count, "status": "WARNING" if duplicate_count else "PASS"}

    if TARGET_COLUMN in frame.columns:
        target = frame[TARGET_COLUMN].dropna()
        checks["target_distribution"] = {
            "min": float(target.min()) if len(target) else None,
            "max": float(target.max()) if len(target) else None,
            "mean": float(target.mean()) if len(target) else None,
            "status": "PASS" if len(target) else "FAIL",
        }

    extreme_counts: dict[str, int] = {}
    for column, threshold in (("AveRooms", 50), ("AveOccup", 20), ("Population", 20000)):
        if column in frame.columns:
            count = int((frame[column] > threshold).sum())
            extreme_counts[column] = count
            if count:
                warnings.append(str(count) + " extreme values above the review threshold in " + column)
    checks["extreme_values"] = {"counts": extreme_counts, "status": "WARNING" if any(extreme_counts.values()) else "PASS"}

    status = "FAIL" if errors else "PASS"
    report = {
        "status": status,
        "observations": len(frame),
        "checks": checks,
        "errors": errors,
        "warnings": warnings,
        "data_sha256": sha256_file(data_path),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    LOGGER.info("Data quality status: %s - report: %s", status, report_path)
    return report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=Path("data/raw/california_housing.csv"))
    parser.add_argument("--config", type=Path, default=Path("configs/params.yaml"))
    parser.add_argument("--report", type=Path, default=Path("reports/data_quality.json"))
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    report = validate_dataset(args.data, args.config, args.report)
    return 1 if report["status"] == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main())
