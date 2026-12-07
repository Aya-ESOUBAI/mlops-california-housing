"""Détection de dérive (PSI + KS) entre les données de référence et le trafic récent."""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import ks_2samp

from src.monitoring.simulate import FEATURES, load_reference

PSI_THRESHOLD = 0.2
MIN_SAMPLES = 200


def psi(ref: np.ndarray, cur: np.ndarray, bins: int = 10) -> float:
    edges = np.unique(np.quantile(ref, np.linspace(0, 1, bins + 1)))
    edges[0], edges[-1] = -np.inf, np.inf
    r = np.histogram(ref, edges)[0] / len(ref)
    c = np.histogram(cur, edges)[0] / len(cur)
    r, c = np.clip(r, 1e-4, None), np.clip(c, 1e-4, None)
    return float(np.sum((c - r) * np.log(c / r)))


def load_recent(log_path: str, last: int) -> pd.DataFrame:
    rows = [json.loads(line)["features"]
            for line in Path(log_path).read_text().splitlines() if line.strip()]
    return pd.DataFrame(rows).tail(last)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--log", default="logs/predictions.jsonl")
    parser.add_argument("--data", default=None)
    parser.add_argument("--last", type=int, default=500)
    parser.add_argument("--output", default="reports/drift_report.json")
    args = parser.parse_args()

    if not Path(args.log).exists():
        print(
            f"Journal introuvable : {args.log}. Lance d'abord un scénario "
            "(python -m src.monitoring.simulate) et vérifie que l'API peut écrire dans logs/ "
            "(make serve corrige les droits ; sinon : chmod a+rwx logs)."
        )
        sys.exit(2)

    ref = load_reference(args.data)
    cur = load_recent(args.log, args.last)
    if len(cur) < MIN_SAMPLES:
        print(f"Pas assez de données ({len(cur)} < {MIN_SAMPLES})")
        sys.exit(2)

    features = {}
    for name in FEATURES:
        p = psi(ref[name].to_numpy(), cur[name].to_numpy())
        ks = ks_2samp(ref[name], cur[name])
        features[name] = {
            "psi": round(p, 4),
            "ks_statistic": round(float(ks.statistic), 4),
            "ks_pvalue": float(ks.pvalue),
            "drift": p > PSI_THRESHOLD,
        }

    drifted = [n for n, v in features.items() if v["drift"]]
    report = {
        "n_reference": len(ref),
        "n_current": len(cur),
        "psi_threshold": PSI_THRESHOLD,
        "alert": bool(drifted),
        "drifted_features": drifted,
        "features": features,
    }
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(json.dumps(report, indent=2))
    print(f"ALERTE dérive : {drifted}" if drifted else "Aucune dérive détectée")
    sys.exit(1 if drifted else 0)


if __name__ == "__main__":
    main()