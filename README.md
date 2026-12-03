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

## CI GitHub Actions

`.github/workflows/ci.yml` crée un `.venv` propre et exécute le lint, le pipeline, les scénarios quality gate, les tests avec couverture, l'export OpenAPI et le build Docker. Après votre commit, poussez `feat/etu1-phase2` pour déclencher le scénario vert. Pour vérifier le scénario rouge, dans GitHub: **Actions → Phase 2 CI → Run workflow → branch `feat/etu1-phase2` → `gate_scenario: degraded`**. Ce dispatch vérifie un résultat `REJECT`, puis échoue volontairement afin de démontrer une CI rouge.

Commandes GitHub CLI équivalentes:

```bash
git push origin feat/etu1-phase2
gh run list --workflow ci.yml --branch feat/etu1-phase2 --limit 5
gh workflow run ci.yml --ref feat/etu1-phase2 -f gate_scenario=degraded
gh run list --workflow ci.yml --branch feat/etu1-phase2 --limit 5
```

## Résultats actuels

La meilleure validation observée est actuellement le Random Forest. Les valeurs exactes sont disponibles dans `reports/model_comparison.json` et `evidence/phase1/`.

## Commandes Git

Le travail de Phase 2 reste sur `feat/etu1-phase2`. Aucun commit, push, merge ou tag n'est effectué automatiquement.