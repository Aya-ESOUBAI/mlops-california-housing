import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import yaml  # noqa: E402

from src.registry.model_registry import promote_alias, promote_registered_version  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--alias", choices=["candidate", "staging", "production"], required=True)
    parser.add_argument("--config", type=Path, default=Path("configs/params.yaml"))
    parser.add_argument("--gate", type=Path, default=Path("reports/gate_decision.json"))
    parser.add_argument("--comparison", type=Path, default=Path("reports/model_comparison.json"))
    parser.add_argument("--smoke-passed", action="store_true")
    parser.add_argument("--version", help="Promote an explicitly selected ACCEPT version")
    args = parser.parse_args()
    project_root = Path(__file__).resolve().parents[1]
    config = yaml.safe_load((project_root / args.config).read_text(encoding="utf-8"))
    try:
        if args.version is not None:
            result = promote_registered_version(
                tracking_uri=config["mlflow"]["tracking_uri"],
                registered_name=config["mlflow"]["registered_model_name"],
                project_root=project_root,
                alias=args.alias,
                version_number=args.version,
                smoke_passed=args.smoke_passed,
            )
        else:
            result = promote_alias(
                tracking_uri=config["mlflow"]["tracking_uri"],
                registered_name=config["mlflow"]["registered_model_name"],
                gate_path=project_root / args.gate,
                comparison_path=project_root / args.comparison,
                project_root=project_root,
                alias=args.alias,
                smoke_passed=args.smoke_passed,
            )
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
