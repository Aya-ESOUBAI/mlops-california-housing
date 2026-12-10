"""Performance réelle du modèle : jointure prédictions et retours terrain.

Lit le journal des prédictions et le journal des retours, joint sur prediction_id,
calcule MAE, RMSE, R² et biais par version du modèle, puis écrit un rapport JSON.

Codes de sortie : 0 performance conforme, 1 seuil franchi, 2 pas assez de retours.
"""
from __future__ import annotations

import argparse
import json
import math
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from src.monitoring.feedback_log import feedback_path
from src.monitoring.prediction_log import log_path as prediction_log_path

MAX_MAE = 0.45
MIN_R2 = 0.70
MIN_PAIRS = 30
EXIT_CODES = {"ok": 0, "alert": 1, "insufficient_data": 2}


def load_jsonl(path: Path) -> list[dict]:
    """Lit un fichier JSONL en ignorant les lignes vides ou corrompues."""
    records: list[dict] = []
    try:
        with path.open(encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    except FileNotFoundError:
        return []
    return records


def join_pairs(predictions: list[dict], feedback: list[dict]) -> list[tuple[str, float, float]]:
    """Retourne (version, valeur réelle, prédiction) pour chaque retour rattaché à une prédiction."""
    by_id: dict[str, dict] = {}
    for record in predictions:
        prediction_id = record.get("prediction_id")
        if prediction_id and prediction_id not in by_id:
            by_id[prediction_id] = record

    pairs: list[tuple[str, float, float]] = []
    seen: set[str] = set()
    for record in feedback:
        prediction_id = record.get("prediction_id")
        prediction = by_id.get(prediction_id)
        if prediction is None or prediction_id in seen:
            continue
        try:
            actual = float(record["actual_value"])
            predicted = float(prediction["prediction"])
        except (KeyError, TypeError, ValueError):
            continue
        if not (math.isfinite(actual) and math.isfinite(predicted)):
            continue
        seen.add(prediction_id)
        pairs.append((str(prediction.get("model_version", "unknown")), actual, predicted))
    return pairs


def compute_metrics(actual: list[float], predicted: list[float]) -> dict:
    y = np.asarray(actual, dtype=float)
    p = np.asarray(predicted, dtype=float)
    errors = p - y
    ss_tot = float(np.sum((y - y.mean()) ** 2))
    r2 = round(1 - float(np.sum(errors**2)) / ss_tot, 4) if ss_tot > 0 else None
    return {
        "n": int(len(y)),
        "mae": round(float(np.mean(np.abs(errors))), 4),
        "rmse": round(float(np.sqrt(np.mean(errors**2))), 4),
        "r2": r2,
        "mean_error": round(float(np.mean(errors)), 4),
    }


def build_report(
    pairs: list[tuple[str, float, float]],
    *,
    max_mae: float,
    min_r2: float,
    min_pairs: int,
    n_predictions: int,
    n_feedback: int,
) -> dict:
    versions: dict[str, dict] = {}
    for version in sorted({version for version, _, _ in pairs}):
        subset = [(actual, predicted) for v, actual, predicted in pairs if v == version]
        metrics = compute_metrics([a for a, _ in subset], [p for _, p in subset])
        metrics["sufficient_data"] = metrics["n"] >= min_pairs
        versions[version] = metrics

    reasons: list[str] = []
    for version, metrics in versions.items():
        if not metrics["sufficient_data"]:
            continue
        if metrics["mae"] > max_mae:
            reasons.append(f"version {version}: MAE {metrics['mae']} > {max_mae}")
        if metrics["r2"] is not None and metrics["r2"] < min_r2:
            reasons.append(f"version {version}: R2 {metrics['r2']} < {min_r2}")

    if not any(m["sufficient_data"] for m in versions.values()):
        status = "insufficient_data"
    elif reasons:
        status = "alert"
    else:
        status = "ok"

    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": status,
        "alert": status == "alert",
        "n_predictions": n_predictions,
        "n_feedback": n_feedback,
        "n_matched": len(pairs),
        "thresholds": {"max_mae": max_mae, "min_r2": min_r2, "min_pairs": min_pairs},
        "reasons": reasons,
        "by_model_version": versions,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Performance réelle à partir des retours terrain")
    parser.add_argument("--predictions", default=None)
    parser.add_argument("--feedback", default=None)
    parser.add_argument("--output", default="reports/performance_reelle.json")
    parser.add_argument("--last", type=int, default=None,
                        help="ne garder que les N derniers retours")
    parser.add_argument("--max-mae", type=float, default=MAX_MAE)
    parser.add_argument("--min-r2", type=float, default=MIN_R2)
    parser.add_argument("--min-pairs", type=int, default=MIN_PAIRS)
    args = parser.parse_args(argv)
    if args.last is not None and args.last <= 0:
        parser.error("--last doit être strictement positif")

    predictions = load_jsonl(Path(args.predictions) if args.predictions else prediction_log_path())
    feedback = load_jsonl(Path(args.feedback) if args.feedback else feedback_path())
    if args.last is not None:
        feedback = feedback[-args.last:]

    pairs = join_pairs(predictions, feedback)
    report = build_report(
        pairs,
        max_mae=args.max_mae,
        min_r2=args.min_r2,
        min_pairs=args.min_pairs,
        n_predictions=len(predictions),
        n_feedback=len(feedback),
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")

    for version, metrics in report["by_model_version"].items():
        print(
            f"version {version}: n={metrics['n']} MAE={metrics['mae']} "
            f"RMSE={metrics['rmse']} R2={metrics['r2']} biais={metrics['mean_error']}"
        )
    if report["status"] == "insufficient_data":
        print(f"Pas assez de retours ({len(pairs)} paires, minimum {args.min_pairs})")
    elif report["status"] == "alert":
        print("ALERTE performance réelle : " + "; ".join(report["reasons"]))
    else:
        print("Performance réelle conforme aux seuils")
    return EXIT_CODES[report["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
