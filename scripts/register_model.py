import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import yaml  # noqa: E402

from src.registry.model_registry import register_candidate  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=Path("configs/params.yaml"))
    parser.add_argument("--gate", type=Path, default=Path("reports/gate_decision.json"))
    parser.add_argument("--comparison", type=Path, default=Path("reports/model_comparison.json"))
    args = parser.parse_args()
    project_root = Path(__file__).resolve().parents[1]
    config = yaml.safe_load((project_root / args.config).read_text(encoding="utf-8"))
    result = register_candidate(
        tracking_uri=config["mlflow"]["tracking_uri"],
        registered_name=config["mlflow"]["registered_model_name"],
        gate_path=project_root / args.gate,
        comparison_path=project_root / args.comparison,
        project_root=project_root,
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
