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
