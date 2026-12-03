import argparse
import json
import sys
import urllib.error
import urllib.request



VALID_INPUT = {
    "MedInc": 8.3252,
    "HouseAge": 41.0,
    "AveRooms": 6.984127,
    "AveBedrms": 1.023809,
    "Population": 322.0,
    "AveOccup": 2.555556,
    "Latitude": 37.88,
    "Longitude": -122.23,
}


def get_json(url: str) -> tuple[int, dict | str]:
    with urllib.request.urlopen(url, timeout=10) as response:
        return response.status, json.loads(response.read().decode("utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--expected-alias", choices=["candidate", "staging", "production"])
    args = parser.parse_args()
    try:
        health_status, health = get_json(args.base_url + "/health")
        request = urllib.request.Request(
            args.base_url + "/predict",
            data=json.dumps(VALID_INPUT).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=10) as response:
            prediction_status = response.status
            prediction = json.loads(response.read().decode("utf-8"))
        info_status, info = get_json(args.base_url + "/model-info")
        with urllib.request.urlopen(args.base_url + "/metrics", timeout=10) as response:
            metrics_status = response.status
            metrics = response.read().decode("utf-8")
    except (urllib.error.URLError, urllib.error.HTTPError) as exc:
        print(f"Smoke test failed: {exc}", file=sys.stderr)
        return 1

    result = {
        "health": {"status": health_status, "body": health},
        "predict": {"status": prediction_status, "body": prediction},
        "model_info": {"status": info_status, "body": info},
        "metrics": {"status": metrics_status, "body": metrics},
    }
    print(json.dumps(result, indent=2, ensure_ascii=False))
    required_statuses = [health_status, prediction_status, info_status, metrics_status]
    if not all(status == 200 for status in required_statuses):
        return 1
    if not prediction.get("prediction_id") or not prediction.get("model_version"):
        return 1
    if args.expected_alias and health.get("alias") != args.expected_alias:
        print(
            f"Smoke test expected alias {args.expected_alias!r}, "
            f"got {health.get('alias')!r}",
            file=sys.stderr,
        )
        return 1
    if info.get("quality_gate_decision") != "ACCEPT":
        print("Smoke test requires a model accepted by the quality gate", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
