"""Métriques au format texte Prometheus, sans dépendance externe.

Le registre vit en mémoire : il repart de zéro quand le conteneur redémarre.
Le journal des prédictions (prediction_log.py) conserve, lui, l'historique sur disque.
"""
from __future__ import annotations

import threading
from collections import defaultdict

LATENCY_BUCKETS = (0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5)
# Valeurs prédites en centaines de milliers de dollars (cible plafonnée à 5,0).
PREDICTION_BUCKETS = (0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0)


def _escape(value: object) -> str:
    return str(value).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def _labels(**labels: object) -> str:
    if not labels:
        return ""
    return "{" + ",".join(f'{key}="{_escape(value)}"' for key, value in labels.items()) + "}"


class Histogram:
    """Histogramme cumulatif compatible histogram_quantile() de Prometheus."""

    def __init__(self, buckets: tuple[float, ...]) -> None:
        self.buckets = buckets
        self.counts = [0] * len(buckets)
        self.total = 0
        self.sum = 0.0

    def observe(self, value: float) -> None:
        self.total += 1
        self.sum += value
        for index, bound in enumerate(self.buckets):
            if value <= bound:
                self.counts[index] += 1

    def render(self, name: str, **labels: object) -> list[str]:
        lines = []
        for bound, count in zip(self.buckets, self.counts):
            lines.append(f"{name}_bucket{_labels(**labels, le=bound)} {count}")
        lines.append(f"{name}_bucket{_labels(**labels, le='+Inf')} {self.total}")
        lines.append(f"{name}_sum{_labels(**labels)} {self.sum}")
        lines.append(f"{name}_count{_labels(**labels)} {self.total}")
        return lines


class MetricsRegistry:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._http_requests: dict[tuple[str, str, int], int] = defaultdict(int)
        self._http_latency: dict[str, Histogram] = {}
        self._prediction_values = Histogram(PREDICTION_BUCKETS)
        self._missing_inputs: dict[str, int] = defaultdict(int)
        self._feature_sum: dict[str, float] = defaultdict(float)
        self._feature_count: dict[str, int] = defaultdict(int)
        self._log_errors = 0

    def observe_request(self, method: str, path: str, status: int, seconds: float) -> None:
        with self._lock:
            self._http_requests[(method, path, status)] += 1
            histogram = self._http_latency.setdefault(path, Histogram(LATENCY_BUCKETS))
            histogram.observe(seconds)

    def observe_prediction(self, value: float, features: dict[str, float]) -> None:
        with self._lock:
            self._prediction_values.observe(value)
            for name, number in features.items():
                self._feature_sum[name] += number
                self._feature_count[name] += 1

    def observe_missing_input(self, feature: str) -> None:
        with self._lock:
            self._missing_inputs[feature] += 1

    def observe_log_error(self) -> None:
        with self._lock:
            self._log_errors += 1

    def render(self, model_info: dict[str, str] | None = None) -> str:
        with self._lock:
            lines: list[str] = []
            lines += [
                "# HELP housing_http_requests_total HTTP requests by method, route and status code.",
                "# TYPE housing_http_requests_total counter",
            ]
            for (method, path, status), count in sorted(self._http_requests.items()):
                lines.append(
                    f"housing_http_requests_total{_labels(method=method, path=path, status=status)} {count}"
                )
            lines += [
                "# HELP housing_http_request_duration_seconds HTTP request latency in seconds.",
                "# TYPE housing_http_request_duration_seconds histogram",
            ]
            for path, histogram in sorted(self._http_latency.items()):
                lines += histogram.render("housing_http_request_duration_seconds", path=path)
            lines += [
                "# HELP housing_prediction_value Distribution of predicted values (hundreds of thousands of USD).",
                "# TYPE housing_prediction_value histogram",
            ]
            lines += self._prediction_values.render("housing_prediction_value")
            lines += [
                "# HELP housing_input_missing_values_total Missing input fields seen in rejected requests.",
                "# TYPE housing_input_missing_values_total counter",
            ]
            for feature, count in sorted(self._missing_inputs.items()):
                lines.append(f"housing_input_missing_values_total{_labels(feature=feature)} {count}")
            lines += [
                "# HELP housing_input_feature_sum Sum of accepted input values per feature.",
                "# TYPE housing_input_feature_sum counter",
            ]
            for feature, total in sorted(self._feature_sum.items()):
                lines.append(f"housing_input_feature_sum{_labels(feature=feature)} {total}")
            lines += [
                "# HELP housing_input_feature_count Number of accepted input values per feature.",
                "# TYPE housing_input_feature_count counter",
            ]
            for feature, count in sorted(self._feature_count.items()):
                lines.append(f"housing_input_feature_count{_labels(feature=feature)} {count}")
            lines += [
                "# HELP housing_prediction_log_errors_total Failed writes to the prediction log.",
                "# TYPE housing_prediction_log_errors_total counter",
                f"housing_prediction_log_errors_total {self._log_errors}",
            ]
            if model_info:
                lines += [
                    "# HELP housing_model_info Active model version and alias (value is always 1).",
                    "# TYPE housing_model_info gauge",
                    f"housing_model_info{_labels(**model_info)} 1",
                ]
            return "\n".join(lines) + "\n"
