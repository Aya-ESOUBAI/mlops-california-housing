"""Journal des retours terrain : valeur réelle observée pour un prediction_id.

Chemin : variable d'environnement FEEDBACK_LOG_PATH (défaut logs/feedback.jsonl).
"""
from __future__ import annotations

import json
import logging
import os
import threading
from datetime import datetime, timezone
from pathlib import Path

from src.monitoring.prediction_log import log_path as prediction_log_path

DEFAULT_FEEDBACK_PATH = "logs/feedback.jsonl"
_lock = threading.Lock()
logger = logging.getLogger(__name__)


def feedback_path() -> Path:
    return Path(os.environ.get("FEEDBACK_LOG_PATH", DEFAULT_FEEDBACK_PATH))


def _contains(path: Path, prediction_id: str) -> bool:
    """Vrai si une ligne du fichier JSONL porte ce prediction_id."""
    try:
        with path.open(encoding="utf-8") as handle:
            for line in handle:
                if prediction_id not in line:
                    continue
                try:
                    if json.loads(line).get("prediction_id") == prediction_id:
                        return True
                except json.JSONDecodeError:
                    continue
    except FileNotFoundError:
        return False
    return False


def record_feedback(prediction_id: str, actual_value: float) -> str:
    """Enregistre un retour. Retourne recorded, unknown_prediction, duplicate ou storage_error."""
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "prediction_id": prediction_id,
        "actual_value": actual_value,
    }
    line = json.dumps(record, ensure_ascii=False, separators=(",", ":"))
    try:
        with _lock:
            if not _contains(prediction_log_path(), prediction_id):
                return "unknown_prediction"
            path = feedback_path()
            if _contains(path, prediction_id):
                return "duplicate"
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8") as handle:
                handle.write(line + "\n")
    except OSError as exc:
        logger.error("Cannot access feedback storage: %s", exc)
        return "storage_error"
    return "recorded"
