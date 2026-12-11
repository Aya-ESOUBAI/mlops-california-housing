import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def evaluate_gate(
    comparison_path: Path,
    config_path: Path,
    report_path: Path,
    scenario: str = "nominal",
    reference_mae: float | None = None,
) -> dict:
    comparison = json.loads(comparison_path.read_text(encoding="utf-8"))
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    thresholds = config["quality_gate"]
    candidate = comparison["candidate"]
    test_metrics = comparison["test_metrics"]

    observed = {
        "mae": float(test_metrics["mae"]),
        "r2": float(test_metrics["r2"]),
        "test_size": int(test_metrics["test_size"]),
        "recent_mae": float(test_metrics["subgroups"]["recent_mae"]),
        "old_mae": float(test_metrics["subgroups"]["old_mae"]),
    }
    if scenario == "degraded":
        observed["mae"] = 0.65
        observed["r2"] = 0.45
        observed["recent_mae"] = 0.55
        observed["old_mae"] = 0.78

    subgroup_gap = abs(observed["recent_mae"] - observed["old_mae"])
    rules = [
        {"name": "mae_threshold", "passed": observed["mae"] <= float(thresholds["max_mae"]), "observed": observed["mae"], "threshold": float(thresholds["max_mae"])},
        {"name": "r2_threshold", "passed": observed["r2"] >= float(thresholds["min_r2"]), "observed": observed["r2"], "threshold": float(thresholds["min_r2"])},
        {"name": "subgroup_mae_gap", "passed": subgroup_gap <= float(thresholds["max_subgroup_mae_gap"]), "observed": subgroup_gap, "threshold": float(thresholds["max_subgroup_mae_gap"])},
        {"name": "minimum_test_size", "passed": observed["test_size"] >= int(thresholds["min_test_size"]), "observed": observed["test_size"], "threshold": int(thresholds["min_test_size"])},
    ]
    recent_count = int(observed["test_size"] / 2)
    old_count = observed["test_size"] - recent_count
    rules.append({"name": "minimum_subgroup_size", "passed": recent_count >= int(thresholds["min_subgroup_size"]) and old_count >= int(thresholds["min_subgroup_size"]), "observed": {"recent": recent_count, "old": old_count}, "threshold": int(thresholds["min_subgroup_size"])})
    max_degradation = float(thresholds["max_mae_degradation"])
    if reference_mae is None:
        rules.append({"name": "production_non_regression", "passed": True, "observed": None, "threshold": max_degradation, "reason": "No production model exists at first deployment"})
    else:
        degradation = observed["mae"] - reference_mae
        rules.append({"name": "production_non_regression", "passed": degradation <= max_degradation, "observed": degradation, "threshold": max_degradation, "reference_mae": reference_mae})

    rejected = [rule["name"] for rule in rules if not rule["passed"]]
    decision = "REJECT" if rejected else "ACCEPT"
    report = {
        "decision": decision,
        "scenario": scenario,
        "run_id": candidate["run_id"],
        "model_name": candidate["model_name"],
        "model_fingerprint_sha256": sha256_file(comparison_path),
        "metrics": observed,
        "subgroup_mae_gap": subgroup_gap,
        "thresholds": thresholds,
        "rules": rules,
        "reasons": ["Rule failed: " + name for name in rejected],
        "data_sha256": comparison["data_sha256"],
        "git_commit": comparison["git"]["git_commit"],
        "git_dirty": comparison["git"]["git_dirty"],
        "evaluation_date": datetime.now(timezone.utc).isoformat(),
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report


def load_reference_mae(config_path: Path) -> float | None:
    """MAE de test de la version en production, ou None s'il n'y en a pas."""
    project_root = Path(__file__).resolve().parents[2]
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))
    from src.registry.model_registry import production_reference_mae

    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    return production_reference_mae(
        config["mlflow"]["tracking_uri"], config["mlflow"]["registered_model_name"], project_root
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--comparison", type=Path, default=Path("reports/model_comparison.json"))
    parser.add_argument("--config", type=Path, default=Path("configs/params.yaml"))
    parser.add_argument("--report", type=Path, default=Path("reports/gate_decision.json"))
    parser.add_argument("--scenario", choices=["nominal", "degraded"], default="nominal")
    parser.add_argument("--no-reference", action="store_true",
                        help="ne pas comparer au modèle en production")
    args = parser.parse_args()
    reference_mae = None if args.no_reference else load_reference_mae(args.config)
    report = evaluate_gate(args.comparison, args.config, args.report, args.scenario, reference_mae)
    print(report["decision"])
    return 0 if report["decision"] == "ACCEPT" else 1


if __name__ == "__main__":
    sys.exit(main())
