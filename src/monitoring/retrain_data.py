"""Jeu de ré-entraînement enrichi par les retours terrain.

Joint le journal des prédictions et le journal des retours, puis ajoute ces lignes au
jeu d'entraînement. Garde-fous : jamais de ligne du jeu de test (il reste la référence
de la quality gate), pas de doublon avec le jeu d'entraînement, et les lignes issues de
la validation en sont retirées pour garder une validation propre.

Codes de sortie : 0 jeu écrit, 2 pas assez de retours exploitables, 3 validation trop petite.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from src.monitoring.feedback_log import feedback_path
from src.monitoring.performance import load_jsonl
from src.monitoring.prediction_log import log_path as prediction_log_path
from src.monitoring.simulate import FEATURES

TARGET = "MedHouseVal"
MIN_ROWS = 30
MIN_VALIDATION = 300


def row_keys(frame: pd.DataFrame) -> list[tuple]:
    """Clé d'identification d'une ligne : les 8 variables arrondies à 6 décimales."""
    return [
        tuple(round(float(value), 6) for value in row)
        for row in frame[FEATURES].itertuples(index=False, name=None)
    ]


def feedback_rows(predictions: list[dict], feedback: list[dict]) -> pd.DataFrame:
    """Lignes (variables + valeur réelle) issues de la jointure prédictions et retours."""
    by_id: dict[str, dict] = {}
    for record in predictions:
        prediction_id = record.get("prediction_id")
        if prediction_id and prediction_id not in by_id:
            by_id[prediction_id] = record

    rows: list[dict] = []
    seen: set[str] = set()
    for record in feedback:
        prediction_id = record.get("prediction_id")
        prediction = by_id.get(prediction_id)
        if prediction is None or prediction_id in seen:
            continue
        try:
            actual = float(record["actual_value"])
            values = [float(prediction["features"][name]) for name in FEATURES]
        except (KeyError, TypeError, ValueError):
            continue
        if not all(math.isfinite(value) for value in [*values, actual]):
            continue
        seen.add(prediction_id)
        rows.append({**dict(zip(FEATURES, values)), TARGET: actual})

    frame = pd.DataFrame(rows, columns=[*FEATURES, TARGET])
    frame["_key"] = row_keys(frame)
    return frame.drop_duplicates(subset="_key", keep="last").drop(columns="_key").reset_index(drop=True)


def build_datasets(
    feedback_frame: pd.DataFrame,
    train: pd.DataFrame,
    validation: pd.DataFrame,
    test: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    train_keys = set(row_keys(train))
    test_keys = set(row_keys(test))
    keys = row_keys(feedback_frame)
    in_test = np.array([key in test_keys for key in keys], dtype=bool)
    in_train = np.array([key in train_keys for key in keys], dtype=bool)

    used = feedback_frame.loc[~(in_test | in_train)].reset_index(drop=True)
    used_keys = set(row_keys(used))
    keep_validation = np.array([key not in used_keys for key in row_keys(validation)], dtype=bool)
    new_validation = validation.loc[keep_validation].reset_index(drop=True)
    new_train = pd.concat([train, used[[*FEATURES, TARGET]]], ignore_index=True)

    summary = {
        "feedback_rows": int(len(feedback_frame)),
        "used_rows": int(len(used)),
        "excluded_test_overlap": int(in_test.sum()),
        "excluded_train_overlap": int(in_train.sum()),
        "removed_from_validation": int(len(validation) - len(new_validation)),
        "train_rows": int(len(new_train)),
        "validation_rows": int(len(new_validation)),
        "test_rows_untouched": int(len(test)),
    }
    return new_train, new_validation, summary


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Jeu de ré-entraînement enrichi par les retours terrain")
    parser.add_argument("--predictions", default=None)
    parser.add_argument("--feedback", default=None)
    parser.add_argument("--train", default="data/processed/train.csv")
    parser.add_argument("--validation", default="data/processed/validation.csv")
    parser.add_argument("--test", default="data/processed/test.csv")
    parser.add_argument("--output-dir", default="data/retrain")
    parser.add_argument("--summary", default="reports/retrain_dataset.json")
    parser.add_argument("--last", type=int, default=None, help="ne garder que les N derniers retours")
    parser.add_argument("--min-rows", type=int, default=MIN_ROWS)
    parser.add_argument("--min-validation", type=int, default=MIN_VALIDATION)
    args = parser.parse_args(argv)
    if args.last is not None and args.last <= 0:
        parser.error("--last doit être strictement positif")

    predictions = load_jsonl(Path(args.predictions) if args.predictions else prediction_log_path())
    feedback = load_jsonl(Path(args.feedback) if args.feedback else feedback_path())
    if args.last is not None:
        feedback = feedback[-args.last:]

    frame = feedback_rows(predictions, feedback)
    new_train, new_validation, summary = build_datasets(
        frame,
        pd.read_csv(args.train),
        pd.read_csv(args.validation),
        pd.read_csv(args.test),
    )
    print(
        f"retours={summary['feedback_rows']} utilisés={summary['used_rows']} "
        f"exclus (test)={summary['excluded_test_overlap']} exclus (train)={summary['excluded_train_overlap']} "
        f"retirés de la validation={summary['removed_from_validation']} "
        f"train={summary['train_rows']} validation={summary['validation_rows']}"
    )
    if summary["used_rows"] < args.min_rows:
        print(f"Pas assez de retours exploitables ({summary['used_rows']} < {args.min_rows})")
        return 2
    if summary["validation_rows"] < args.min_validation:
        print(f"Validation trop petite ({summary['validation_rows']} < {args.min_validation})")
        return 3

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    train_out = output_dir / "train.csv"
    validation_out = output_dir / "validation.csv"
    new_train.to_csv(train_out, index=False)
    new_validation.to_csv(validation_out, index=False)

    summary.update(
        {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "last": args.last,
            "train_sha256": sha256_file(train_out),
            "validation_sha256": sha256_file(validation_out),
        }
    )
    summary_path = Path(args.summary)
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Jeu écrit dans {output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
