"""Journal structuré des prédictions (une ligne JSON par prédiction).

Chemin : variable d'environnement PREDICTION_LOG_PATH (défaut logs/predictions.jsonl).
Une erreur d'écriture ne doit jamais faire échouer une prédiction.
"""
from __future__ import annotations

import json
import logging
import os
import threading
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_LOG_PATH = "logs/predictions.jsonl"
_lock = threading.Lock()
logger = logging.getLogger(__name__)


def log_path() -> Path:
    return Path(os.environ.get("PREDICTION_LOG_PATH", DEFAULT_LOG_PATH))


def write_prediction(
    *,
    prediction_id: str,
    model_version: str,
    model_alias: str,
    features: dict[str, float],
    prediction: float,
    latency_ms: float,
) -> bool:
    """Ajoute une entrée au journal. Retourne False si l'écriture échoue."""
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "prediction_id": prediction_id,
        "model_version": model_version,
        "model_alias": model_alias,
        "features": features,
        "prediction": prediction,
        "latency_ms": round(latency_ms, 3),
    }
    line = json.dumps(record, ensure_ascii=False, separators=(",", ":"))
    try:
        path = log_path()
        with _lock:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8") as handle:
                handle.write(line + "\n")
        return True
    except OSError as exc:
        logger.error("Cannot write prediction log: %s", exc)
        return False
