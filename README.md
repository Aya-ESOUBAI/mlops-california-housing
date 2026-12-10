# mlops-california-housing

Projet académique ENSIAS visant à estimer la valeur médiane des quartiers californiens et à démontrer une chaîne MLOps traçable.

## Périmètre

Ce dépôt couvre la Phase 1, Data & Expérimentation, puis prépare les interfaces pour les phases 2 à 4. Le modèle estime une médiane agrégée de quartier et ne prédit pas le prix d'une maison individuelle.

## Architecture

- `src/data/` : ingestion, split reproductible et validation.
- `src/training/` : comparaison MLflow de trois modèles.
- `src/gate/` : quality gate configurable.
- `reports/` : rapports JSON générés.
- `evidence/` : preuves réelles des étapes.
- `mlflow.db` : backend MLflow SQLite local.

## Prérequis

- Python 3.12
- GNU Make
- Docker et Docker Compose (pour les phases suivantes)
- `.venv` recommandé

## Installation sur machine propre

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

## Dataset

Le dataset est téléchargé automatiquement par `fetch_california_housing(as_frame=True)`. Il contient 20 640 observations, huit features numériques et `MedHouseVal`.

Le fichier brut est `data/raw/california_housing.csv`; l'intégrité est vérifiée avec `data/raw/CHECKSUMS.txt`. Le dictionnaire est disponible dans `data/DATA_DICTIONARY.md`.

Limites : données historiques de 1990, cible plafonnée autour de 500 000 dollars, valeurs extrêmes, biais géographiques et absence de garantie sur le marché actuel.

## Pipeline

```bash
make pipeline
```

La commande exécute ingestion, préparation 70/15/15 avec graine 42, validation, entraînement répété, évaluation et quality gate.

Commandes individuelles :

```bash
make ingest
make prepare
make validate
make train
make gate
make test
```

## MLflow

Le backend local est SQLite via `sqlite:///mlflow.db`. Les artefacts sont stockés sous `mlartifacts/` lorsque configurés.

```bash
mlflow server --backend-store-uri sqlite:///mlflow.db --default-artifact-root ./mlartifacts --host 127.0.0.1 --port 5000
```

## Quality gate

Seuils initiaux :

- MAE ≤ 0,45
- R² ≥ 0,70
- écart MAE inter-sous-groupes ≤ 0,15
- dégradation MAE ≤ 0,02 face à la production si disponible
- tailles minimales du test et des sous-groupes

À la phase 1, aucun modèle de production n'existe; la règle de non-régression est donc documentée comme non applicable.

## Tests

```bash
make test
```

Les rapports de couverture sont écrits dans `htmlcov/` et le terminal.

## Phase 2 — API et Model Registry

```bash
make pipeline
make promote-staging
MLFLOW_MODEL_ALIAS=staging make serve
.venv/bin/python scripts/smoke_api.py --expected-alias staging
make promote-production
```

L'API expose `/health`, `/predict`, `/model-info` et `/metrics` sur le port 8000.
`make pipeline` enregistre le run accepté par la quality gate. Le registre MLflow utilise SQLite, des chemins d'artefacts résolus depuis la racine du dépôt et les alias `candidate`, `staging` et `production`.
Le contrat est documenté dans `docs/contrat_api.md`; le schéma réel est dans `docs/openapi.json`.
Les tests d'API utilisent un registre temporaire et n'exigent pas que `mlflow.db` soit préinitialisée.
Le rollback exige une version antérieure existante, `ACCEPT`, staged et chargeable; la production n'est changée qu'après le smoke test staging. Consultez `docs/strategie_deploiement.md`.
Dans le registre local vérifié pendant cette phase, le rollback réel vers la version 3 s'exécute avec `make rollback-production ROLLBACK_VERSION=3`; sur un autre registre, remplacez `3` par une version antérieure réellement disponible.

## Phase 3 — Monitoring et dérive

L'API est instrumentée avec Prometheus (`GET /metrics`) et journalise chaque prédiction dans `logs/predictions.jsonl` (`prediction_id`, `model_version`, horodatage, variables, prédiction, latence). Le runbook et les seuils d'alerte sont dans `docs/runbook.md`.

```bash
MLFLOW_MODEL_ALIAS=production make serve
make monitor-up
```

Prometheus est accessible sur http://localhost:9090 (cible de l'API visible dans `/targets`).

### Scénarios stable et dégradé

L'ordre compte : la détection de dérive lit les 500 dernières entrées du journal.

```bash
# Stable : aucune alerte attendue (code de sortie 0)
.venv/bin/python -m src.monitoring.simulate --mode stable --n 500
.venv/bin/python -m src.monitoring.drift --last 500 --output reports/drift_report_stable.json; echo $?

# Dégradé : MedInc +30 % et ~5 % de requêtes invalides, alerte attendue (code de sortie 1)
.venv/bin/python -m src.monitoring.simulate --mode degraded --n 500
.venv/bin/python -m src.monitoring.drift --last 500 --output reports/drift_report_degraded.json; echo $?
```

Résultats de référence (PSI de `MedInc`, seuil d'alerte 0,2) : 0,0182 en stable, 0,2805 en dégradé.

### Limites

- Grafana est configuré (dashboard provisionné dans `monitoring/grafana/`) mais n'a pas pu démarrer dans l'environnement de test ; Prometheus sert de tableau de bord. Le mot de passe Grafana `admin` dans `docker-compose.yml` est un mot de passe de démonstration, à changer hors environnement local.
- La latence n'est pas simulée (dérive de données et erreurs 4xx seulement).
- La détection de dérive est lancée à la demande, sans alerte automatique.

## Phase 4 — Cycle de vie : feedback, promotion, non-promotion, rollback

### Retour terrain et performance réelle

`POST /feedback` enregistre la valeur réelle observée pour un `prediction_id` émis par `/predict` (contrat dans `docs/contrat_api.md`). Les retours sont conservés dans `logs/feedback.jsonl`.

```bash
# Marché stable : valeurs réelles issues du jeu de test (code de sortie 0 attendu)
.venv/bin/python -m src.monitoring.simulate_feedback --mode stable --n 200
.venv/bin/python -m src.monitoring.performance --last 200; echo $?

# Marché +30 % : seuils franchis (code de sortie 1 attendu)
.venv/bin/python -m src.monitoring.simulate_feedback --mode market-shift --n 200
.venv/bin/python -m src.monitoring.performance --last 200; echo $?
```

### Ré-entraînement sur les retours et décision de la quality gate

Les retours simulés pour le ré-entraînement viennent du jeu de validation, jamais du jeu de test, qui reste la référence de la gate. Ne rien commiter entre l'entraînement et la promotion : la promotion vérifie que le commit de la gate est le commit courant.

```bash
.venv/bin/python -m src.monitoring.simulate_feedback --mode stable --n 1500 --data data/processed/validation.csv
.venv/bin/python -m src.monitoring.retrain_data --last 1500
.venv/bin/python src/training/train.py --train-data data/retrain/train.csv --validation-data data/retrain/validation.csv
make gate
```

La gate compare la MAE de test du candidat à celle de la version en production (dégradation maximale 0,02).

- Promotion (gate ACCEPT) : `make register-model`, puis `MLFLOW_MODEL_ALIAS=staging make serve`, puis `make promote-production`.
- Non-promotion (gate REJECT) : `make register-model` et `make promote-staging` sont refusés, les alias ne bougent pas.
- Rollback : `make rollback ROLLBACK_VERSION=1` (staging, smoke test, production, smoke test).

### Résultats de référence

| Cas | MAE de test | Référence (production) | Décision |
|---|---|---|---|
| Candidat A (retours stables) | 0,3490 | 0,3521 | ACCEPT, promu en version 2 |
| Candidat B (retours +30 %) | 0,3691 | 0,3490 | REJECT (+0,0201 pour une tolérance de 0,02) |

Le rollback de la version 2 vers la version 1 a pris 5 min 55 s sous WSL (image déjà construite). Preuves dans `evidence/phase4/`.

### Limites

- Les retours sont simulés à partir des jeux de validation et de test, pas de ventes réelles.
- Le rejet du candidat B tient à 0,0001 : il est réel et reproductible (graines fixes) mais marginal.
- Le jeu de test est fixe : si le marché change vraiment, il devra être renouvelé.
- `make register-model` affiche une trace Python quand la gate rejette (le refus est bien appliqué).

## CI GitHub Actions

Le workflow `.github/workflows/ci.yml` crée un environnement propre et exécute lint, pipeline, quality gate, tests avec couverture, export OpenAPI et build Docker.

Résultats GitHub Actions rapportés pour la phase 2:

| Exécution | Branche / commit | Résultat |
|---|---|---|
| Phase 2 CI #1, nominale | `feat/etu1-phase2`, `9db5fb5` | Push automatique; Success en 3 min 6 s; Quality Gate ACCEPT; lint, pipeline, tests, export OpenAPI et build Docker réussis; artefact `phase2-ci-reports` généré. |
| Phase 2 CI #2, dégradée | `test/phase2-degraded`, `76f3bc5` | Failure attendu en 1 min 27 s; génération dégradée réussie, Quality Gate REJECT, échec volontaire avec `Intentional CI failure: degraded scenario correctly produced REJECT` (code 1); artefact `phase2-ci-reports` généré (145 KB). |

Le scénario dégradé a été dispatché depuis une branche temporaire parce que GitHub Actions exige la présence du workflow sur la branche par défaut pour permettre `workflow_dispatch`. Seul ce déclenchement a été adapté; ne pas fusionner `test/phase2-degraded` dans `main`.

GitHub a signalé la dépréciation de Node.js 20 pour certaines actions; elles ont été exécutées avec Node.js 24. L'avertissement n'a pas bloqué le run nominal. Les résultats ci-dessus sont les runs GitHub; ils sont distincts des preuves CI locales conservées sous `evidence/phase2/`.

## Résultats actuels

La meilleure validation observée est actuellement le Random Forest. Les valeurs exactes sont disponibles dans `reports/model_comparison.json` et `evidence/phase1/`.

## Commandes Git

Le travail de Phase 2 reste sur `feat/etu1-phase2`. Aucun commit, push, merge ou tag n'est effectué automatiquement.