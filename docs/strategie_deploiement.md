# Stratégie de déploiement — Phase 2

## Environnement retenu

Le projet utilise un registre MLflow SQLite local avec deux environnements logiques:

- **staging**: alias `staging`, utilisé pour les tests API et smoke tests.
- **production**: alias `production`, utilisé uniquement après validation du smoke test.

Cette stratégie est proportionnée au périmètre académique. Elle simule des environnements via des alias MLflow et un compose local; elle ne constitue pas une promesse de disponibilité d'une plateforme cloud réelle.

## Critères de promotion

Une promotion est autorisée seulement si:

1. `reports/gate_decision.json` contient `decision: ACCEPT`.
2. Le run MLflow et le modèle candidat correspondent exactement au gate.
3. Le hash des données et le commit Git correspondent.
4. Les tests et smoke tests réussissent.

Toute promotion sans métadonnées cohérentes ou avec une décision `REJECT` échoue.

## Promotion staging

```bash
make register-model
make promote-staging
MLFLOW_MODEL_ALIAS=staging make serve
.venv/bin/python scripts/smoke_api.py --expected-alias staging
```

## Promotion production

```bash
make promote-production
```

`make promote-production` exécute d'abord le smoke test puis appelle le script avec `--smoke-passed`.
La cible utilise la version de l'alias `candidate` pour choisir le tag de l'image API, afin que le conteneur déployé corresponde au modèle promu même si production pointe encore sur une version antérieure.

## Vérification de la version

```bash
curl http://127.0.0.1:8000/model-info
curl http://127.0.0.1:8000/health
```

La réponse doit confirmer la version, l'alias `production` ou `staging`, le run MLflow et la décision `ACCEPT`.

## Rollback

Le rollback est réservé à une version existante antérieure à la production, marquée `ACCEPT`, au statut `READY`, avec les métadonnées de traçabilité présentes et les artefacts effectivement chargeables. La version visée doit d'abord être placée en staging et passer le smoke test. La production n'est modifiée qu'après ce test.

La cible `make rollback-production` exécute ces étapes dans l'ordre et refuse une version absente, rejetée, plus récente/égale à la production, non staged ou dont les artefacts sont absents:

```bash
make rollback-production ROLLBACK_VERSION=3
```

La Phase 2 a testé le rollback de la version 4 vers la version 3 ACCEPT, puis a remis la version 4 en production. Les versions 1 et 2 existent dans le registre mais leurs artefacts n'étaient pas accessibles; elles n'ont donc pas été utilisées.

## Contrôle local reproductible

```bash
docker compose ps --all
make smoke
curl -sS http://127.0.0.1:8000/health
curl -sS http://127.0.0.1:8000/model-info
```

Le résultat final vérifié est l'alias `production`, version `4`, run `dbb9157f6389450ea72f3199d362dbb1`, décision `ACCEPT`.
