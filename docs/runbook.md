# Runbook : observabilité et décisions opérationnelles

## Sources de signaux
- Service : `GET /metrics` (Prometheus, http://localhost:9090)
- Journal des prédictions : `logs/predictions.jsonl`
- Dérive : `python -m src.monitoring.drift` -> `reports/drift_report_*.json`
- Performance réelle : `reports/performance_reelle.json` (phase 4)

## Seuils d'alerte et décisions

| Signal | Seuil d'alerte | Décision / action |
|---|---|---|
| PSI d'une variable clé (ex. MedInc) | > 0,2 | Investiguer ; ouvrir une tâche de ré-entraînement |
| Latence p95 de /predict | > 200 ms (3x le p95 observé de 64 ms) | Vérifier la charge, redimensionner |
| Taux d'erreurs 4xx/5xx | > 2 % | Bloquer la promotion, analyser les logs |
| Métrique réelle (feedback) | MAE > 0,45 ou R² < 0,70 (seuils du cadrage) | Déclencher ré-entraînement / rollback |

## Preuve : scénario stable vs dégradé

| Scénario | PSI MedInc | KS MedInc | Alerte | Code de sortie |
|---|---|---|---|---|
| Stable | 0,0182 | 0,0267 | Non | 0 |
| Dégradé (MedInc +30 %, ~5 % requêtes invalides) | 0,2805 | 0,22 | Oui | 1 |

Dans le scénario dégradé, 21 requêtes sur 500 (4,2 %) ont été rejetées en 422, soit plus que le seuil de 2 % : ce second signal est aussi franchi.

## Procédure en cas d'alerte de dérive
1. Lancer `python -m src.monitoring.drift --last 500` et lire `drifted_features`.
2. Vérifier si le décalage est réel (changement de marché) ou un défaut d'ingestion.
3. Si réel : ouvrir une tâche de ré-entraînement avec les données récentes.
4. Si la performance réelle est sous le seuil : `make rollback` (phase 4).

## Limites déclarées
- Latence non simulée (seulement dérive de données et erreurs 4xx).
- Seuil de latence calibré sur le p95 observé en local (WSL), à recalibrer en production.
- Grafana configuré (dashboard provisionné dans `monitoring/grafana/`) mais non démarré (conteneur resté à l'état Created) : Prometheus sert de tableau de bord.
- Aucune alerte automatique : la détection de dérive est lancée à la demande.

## Performance réelle (phase 4)

```bash
.venv/bin/python -m src.monitoring.performance --last 200
```

Codes de sortie : 0 conforme, 1 seuil franchi (MAE > 0,45 ou R² < 0,70), 2 pas assez de retours (moins de 30 paires). Si le code est 1 : ouvrir une tâche de ré-entraînement sur les données enrichies ; si la version promue est en cause, revenir à la version précédente (voir la procédure de retour arrière).
