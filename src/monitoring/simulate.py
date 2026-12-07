"""Simule du trafic stable ou dégradé vers l'API de prédiction."""
import argparse
import json
import random
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path

import pandas as pd

FEATURES = [
    "MedInc", "HouseAge", "AveRooms", "AveBedrms",
    "Population", "AveOccup", "Latitude", "Longitude",
]


def load_reference(path: str | None) -> pd.DataFrame:
    csv = Path(path) if path else next(Path("data/raw").glob("*.csv"))
    return pd.read_csv(csv)[FEATURES]


def post(url: str, payload: dict) -> int:
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status
    except urllib.error.HTTPError as err:
        return err.code
    except urllib.error.URLError:
        return 0


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["stable", "degraded"], required=True)
    parser.add_argument("--n", type=int, default=500)
    parser.add_argument("--url", default="http://localhost:8000/predict")
    parser.add_argument("--data", default=None)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--shift", type=float, default=1.3,
                        help="facteur appliqué à MedInc en mode dégradé")
    parser.add_argument("--error-rate", type=float, default=0.05,
                        help="part de requêtes invalides en mode dégradé")
    args = parser.parse_args()

    rng = random.Random(args.seed)
    sample = load_reference(args.data).sample(
        args.n, replace=True, random_state=args.seed
    )

    statuses: Counter = Counter()
    for _, row in sample.iterrows():
        payload = {k: float(row[k]) for k in FEATURES}
        if args.mode == "degraded":
            payload["MedInc"] *= args.shift
            if rng.random() < args.error_rate:
                payload.pop("HouseAge")  # requête invalide -> 422
        statuses[post(args.url, payload)] += 1

    print(f"mode={args.mode} n={args.n} statuts={dict(statuses)}")


if __name__ == "__main__":
    main()