# Contrat de l'API de prédiction

## Base URL

Local: `http://127.0.0.1:8000`

## GET /health

Retourne `200` avec `"status": "ready"` lorsque le modèle est chargé.
Retourne `503` avec `"status": "not_ready"` lorsque le modèle est indisponible.

## POST /predict

Corps JSON, tous les champs obligatoires:

| Champ | Type | Borne |
|---|---|---|
| MedInc | nombre fini | 0 à 30 |
| HouseAge | nombre fini | 0 à 100 |
| AveRooms | nombre fini | 0 à 500 |
| AveBedrms | nombre fini | 0 à 50 |
| Population | nombre fini | 0 à 100000 |
| AveOccup | nombre fini | 0 à 5000 |
| Latitude | nombre fini | -90 à 90 |
| Longitude | nombre fini | -180 à 180 |

Champs manquants, types invalides, valeurs infinies/NaN et valeurs hors bornes retournent HTTP 422.

Réponse:

```json
{
  "prediction": 2.34,
  "unit": "hundreds_of_thousands_of_USD",
  "model_version": "1",
  "prediction_id": "uuid",
  "disclaimer": "This is an estimated median value for a California housing block group, not an individual property price."
}
```

## GET /model-info

Retourne le nom du modèle, sa version active, son alias actif, le run MLflow, les métriques, la décision de quality gate et les références de traçabilité.

## GET /metrics

Retourne des compteurs au format texte compatible Prometheus:

- `housing_model_loaded`
- `housing_prediction_requests_total`
- `housing_prediction_errors_total`

Le schéma OpenAPI réel est exporté dans `docs/openapi.json`.

## POST /feedback

Enregistre la valeur réelle observée (par exemple le prix de vente) pour une prédiction déjà émise.

Corps JSON, tous les champs obligatoires, aucun champ supplémentaire:

| Champ | Type | Règle |
|---|---|---|
| prediction_id | UUID (texte) | Doit correspondre à un `prediction_id` du journal des prédictions |
| actual_value | nombre fini | Supérieur à 0 et au plus 50, même unité que la prédiction (centaines de milliers de dollars) |

Réponses:

- `201`: `{"status": "recorded", "prediction_id": "uuid"}`
- `404`: `prediction_id` inconnu
- `409`: un retour existe déjà pour ce `prediction_id`
- `422`: corps invalide (UUID mal formé, valeur hors règle, champ manquant ou supplémentaire)
- `503`: le retour n'a pas pu être écrit

Le retour est conservé dans `logs/feedback.jsonl` (chemin configurable avec `FEEDBACK_LOG_PATH`). Le compteur `housing_feedback_recorded_total` est exposé sur `/metrics`.
