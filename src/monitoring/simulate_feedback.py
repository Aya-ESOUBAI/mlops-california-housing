"""Simule des prédictions suivies de leur retour terrain (valeur réelle observée).

Les valeurs réelles viennent du jeu de test mis de côté (data/processed/test.csv).
Mode market-shift : les prix réels sont multipliés par --shift (marché qui a changé).
"""
import argparse
import json
import urllib.error
import urllib.request
from collections import Counter

import pandas as pd

from src.monitoring.simulate import FEATURES


def post_json(url: str, payload: dict) -> tuple[int, dict]:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status, json.loads(response.read().decode())
    except urllib.error.HTTPError as err:
        return err.code, {}
    except urllib.error.URLError:
        return 0, {}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["stable", "market-shift"], required=True)
    parser.add_argument("--n", type=int, default=200)
    parser.add_argument("--api-url", default="http://localhost:8000")
    parser.add_argument("--data", default="data/processed/test.csv")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--shift", type=float, default=1.3,
                        help="facteur appliqué aux prix réels en mode market-shift")
    args = parser.parse_args()

    frame = pd.read_csv(args.data)
    sample = frame.sample(args.n, replace=args.n > len(frame), random_state=args.seed)

    statuses: Counter = Counter()
    for _, row in sample.iterrows():
        status, body = post_json(
            f"{args.api_url}/predict", {name: float(row[name]) for name in FEATURES}
        )
        prediction_id = body.get("prediction_id")
        if status != 200 or not prediction_id:
            statuses[f"predict_{status}"] += 1
            continue
        actual = float(row["MedHouseVal"])
        if args.mode == "market-shift":
            actual *= args.shift
        status, _ = post_json(
            f"{args.api_url}/feedback", {"prediction_id": prediction_id, "actual_value": actual}
        )
        statuses[f"feedback_{status}"] += 1

    print(f"mode={args.mode} n={args.n} statuts={dict(statuses)}")
    if statuses.get("feedback_201", 0) == 0:
        raise SystemExit("Aucun retour enregistré : l'API est-elle démarrée ?")


if __name__ == "__main__":
    main()
