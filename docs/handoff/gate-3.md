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
- Validation indépendante (étudiante 1, commit 6817f45) : stable PSI MedInc 0,0182 (aucune alerte, code 0) ; dégradé PSI MedInc 0,3016 (alerte, code 1) ; journal sans erreur ; Prometheus 1/1 UP.

## Limites connues
- Latence non simulée
- Seuil de latence calibré sur le p95 observé en local (WSL), à recalibrer en production
- Grafana démarré sur le port 3001 (le port 3000 était indisponible sous Windows) ; tableau de bord provisionné dans `monitoring/grafana/` (captures 21a, 21b). Prometheus reste disponible sur le port 9090.
- Dérive lancée à la demande, sans alerte automatique
- Le dossier `logs/` est en droits 777 pour que l'API non-root puisse écrire : acceptable en démo locale, à remplacer en production par un volume nommé ou un mappage d'UID (remarque de l'étudiante 1).
- La dérive lit les 500 dernières lignes du journal, qui ne contient que les prédictions acceptées : la fenêtre dégradée peut inclure des entrées du scénario stable. Le PSI dégradé varie donc (0,2805 de mon côté, 0,3016 chez l'étudiante 1), mais la conclusion est la même : au-dessus du seuil de 0,2.

## Critères de sortie
- [x] Métriques service et modèle visibles sur /metrics (captures 13, 17)
- [x] Journal structuré avec prediction_id et model_version (capture 14)
- [x] Scénarios stable et dégradé reproductibles (simulate.py)
- [x] Rapport de dérive généré ; alerte sur le dégradé, pas sur le stable (captures 19, 20)
- [x] Runbook avec seuils et décisions associées
- [x] Journal de décisions et matrice de preuves à jour
- [ ] PR mergée, tag gate-3-ok

## Signatures
- Étudiant 2 : Oumaima EL ANSARI, 07/12/2026, commit 6817f45
- Étudiant 1 : Aya ESOUBAI, 07/12/2026, commit 6817f45
