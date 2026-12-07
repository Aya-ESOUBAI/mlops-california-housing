# Observabilité du service (Phase 3, étape C1)

## Démarrer

```bash
make serve          # mlflow + api (alias choisi par MLFLOW_MODEL_ALIAS)
make monitor-up     # prometheus + grafana
```

| Service | Adresse | Accès |
|---|---|---|
| API | http://localhost:8000 (`/metrics`) | — |
| Prometheus | http://localhost:9090 | — |
| Grafana | http://localhost:3001 | admin / admin (lecture anonyme activée) |

Le tableau de bord « California Housing — service et modèle » est provisionné automatiquement
(`monitoring/grafana/`). Arrêt : `make monitor-down`.

## Métriques exposées sur `/metrics`

| Métrique | Type | Rôle |
|---|---|---|
| `housing_http_requests_total{method,path,status}` | compteur | volume et taux d'erreurs 4xx/5xx (les 422 sont comptés) |
| `housing_http_request_duration_seconds{path}` | histogramme | latence p50/p95 |
| `housing_prediction_value` | histogramme | distribution des valeurs prédites (centaines de milliers de $) |
| `housing_input_feature_sum` / `_count{feature}` | compteurs | moyenne des entrées par variable (signal de dérive) |
| `housing_input_missing_values_total{feature}` | compteur | champs manquants dans les requêtes rejetées |
| `housing_model_info{model_version,alias}` | jauge | version et alias actifs |
| `housing_prediction_log_errors_total` | compteur | échecs d'écriture du journal |
| `housing_model_loaded`, `housing_prediction_requests_total`, `housing_prediction_errors_total` | existantes (phase 2) | inchangées |

## Journal des prédictions

Fichier `logs/predictions.jsonl` (monté dans le conteneur sur `/app/logs`), une ligne JSON par prédiction :
`timestamp`, `prediction_id`, `model_version`, `model_alias`, `features`, `prediction`, `latency_ms`.
Une erreur d'écriture ne fait jamais échouer une prédiction : elle incrémente
`housing_prediction_log_errors_total`.

## Limites assumées

- Les compteurs sont en mémoire : ils repartent de zéro au redémarrage du conteneur (Prometheus conserve
  l'historique tant que son conteneur n'est pas supprimé). Le journal sur disque est la source durable.
- Pas de dépendance `prometheus_client` : le format texte est produit par `src/monitoring/metrics.py`,
  pour ne pas modifier `requirements.txt` ni refaire le `pip install` de l'image.
- Grafana et Prometheus ne sont pas lancés par `make serve` ni par la CI.
- Les identifiants Grafana par défaut conviennent à une démo locale, pas à une exposition réseau.

## Droits d'écriture sur `logs/`

L'API s'exécute en `appuser` (UID 100) dans le conteneur, alors que le dossier `logs/` appartient à
l'utilisateur de la machine (souvent UID 1000, droits 755) : sans correction, l'écriture du journal est
refusée sur un clone propre (Linux/WSL natif). `make serve` et `make monitor-up` appliquent donc
`chmod a+rwx logs`. Les fichiers créés par le conteneur restent lisibles par l'utilisateur.

Symptômes si les droits manquent : `housing_prediction_log_errors_total` > 0 dans `/metrics`,
avertissement `ATTENTION` à la fin de `simulate`, et `drift` qui s'arrête avec « Journal introuvable ».
Correction manuelle : `chmod a+rwx logs` (pas besoin de redémarrer l'API).
