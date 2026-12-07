# Gate 3 : fiche de passage de relais (Phase 3, Observabilité et dérive)

## État du projet
- Instrumentation Prometheus : `/metrics` (requêtes, latence, erreurs 4xx/5xx, distribution des prédictions, valeurs par variable, version active)
- Journal structuré : `logs/predictions.jsonl` (prediction_id, model_version, horodatage, variables, prédiction, latence)
- Scénarios : `src/monitoring/simulate.py` (stable / dégradé)
- Dérive : `src/monitoring/drift.py` (PSI + KS) -> `reports/drift_report_*.json`
- Runbook : `docs/runbook.md`

## Prérequis (machine propre)

Installer l'environnement comme décrit dans le README, puis préparer le modèle (les scénarios lisent `data/raw/*.csv`, produit par le pipeline) :

```bash
make pipeline
make promote-staging
MLFLOW_MODEL_ALIAS=staging make serve
.venv/bin/python scripts/smoke_api.py --expected-alias staging
make promote-production
```

Redémarrer ensuite l'API sur l'alias `production` : c'est la première commande de la section suivante.

## Commandes de validation (machine propre)

```bash
MLFLOW_MODEL_ALIAS=production make serve
make monitor-up   # Prometheus (9090) suffit ; Grafana (3001) est optionnel

# Stable : l'alerte ne doit PAS se déclencher (code 0)
.venv/bin/python -m src.monitoring.simulate --mode stable --n 500
.venv/bin/python -m src.monitoring.drift --last 500 --output reports/drift_report_stable.json; echo $?

# Dégradé : l'alerte doit se déclencher (code 1)
.venv/bin/python -m src.monitoring.simulate --mode degraded --n 500
.venv/bin/python -m src.monitoring.drift --last 500 --output reports/drift_report_degraded.json; echo $?
```

L'ordre compte : la dérive lit les 500 dernières entrées du journal.

## Résultats obtenus
- Stable : PSI MedInc = 0,0182, aucune alerte
- Dégradé : PSI MedInc = 0,2805, alerte sur MedInc, 21/500 requêtes en 422

## Limites connues
- Latence non simulée
- Seuil de latence calibré sur le p95 observé en local (WSL), à recalibrer en production
- Grafana configuré (dashboard provisionné dans `monitoring/grafana/`) mais non démarré (conteneur resté à l'état Created) : Prometheus sert de tableau de bord
- Dérive lancée à la demande, sans alerte automatique

## Critères de sortie
- [ ] Métriques service et modèle visibles sur /metrics (captures 13, 17)
- [ ] Journal structuré avec prediction_id et model_version (capture 14)
- [ ] Scénarios stable et dégradé reproductibles (simulate.py)
- [ ] Rapport de dérive généré ; alerte sur le dégradé, pas sur le stable (captures 19, 20)
- [ ] Runbook avec seuils et décisions associées
- [ ] Journal de décisions et matrice de preuves à jour
- [ ] PR mergée, tag gate-3-ok

## Signatures
- Étudiant 2 : <nom>, <date>, commit <hash>
- Étudiant 1 : Aya ESOUBAI, 07/12/2026, commit 6817f45
