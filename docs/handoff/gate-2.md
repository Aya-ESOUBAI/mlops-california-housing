# Handoff — Gate 2

## Bilan technique

- [x] Pipeline phase 1 rejoué: ingestion vérifiée, splits 14 448 / 3 096 / 3 096, qualité PASS, entraînement et gate ACCEPT.
- [x] Modèle MLflow enregistré: version 4, run `dbb9157f6389450ea72f3199d362dbb1`; métadonnées data SHA-256, commit et ACCEPT cohérentes.
- [x] B1–B3 conservés comme validés; aucune reprise du pipeline ni des étapes déjà attestées. Le registre est resté sur v4 ACCEPT.
- [x] B4 vérifié dans WSL Ubuntu avec le contexte Docker natif `default` (`unix:///var/run/docker.sock`), client/serveur 29.1.3 et Compose 2.40.3. Les images API v3/v4 et MLflow ont été préparées sans nettoyage; Compose a démarré les deux services sans rebuild.
- [x] B4: les conteneurs API et MLflow sont `healthy`; `/health`, `/predict`, `/model-info` et `/metrics` ont tous répondu HTTP 200 et l'API a servi la version 4 en production.
- [x] B4: depuis le conteneur API, les trois alias étaient v4 et les artefacts v3/v4 existaient et se chargeaient. C: avait 9,1 Go libres au contrôle final; WSL `/` 941 Go.
- [x] B5 local: lint réussi, 22 tests réussis, couverture 57%, compilation réussie. La validation CI locale en checkout propre et le scénario REJECT sont conservés dans les preuves existantes; aucun run GitHub n'a été déclenché.
- [x] B6: staging v4 vérifié, rollback réel avec tags v4→v3 effectué, staging et production v3 smoke-testés, puis staging et production restaurés sur v4. Tous les alias sont v4 à la fin.
- [x] B6: le contrôle a révélé que `promote-production` pouvait réutiliser le numéro de version de production antérieur pour étiqueter l'image. Le Makefile lit maintenant la version candidate avant le déploiement; le test réel confirme l'image `mlops-california-housing-api:4-3529ed4ff62e` et le modèle servi v4.
- [x] Documentation, matrice des preuves et journal des décisions actualisés.
- [ ] Runs GitHub Actions vert et rouge — à lancer par le responsable après son commit/push.
- [ ] Captures d'écran et signatures humaines Gate 2/Gate 1 — à réaliser par le responsable.
- [ ] Commit, push, PR, merge et tag — volontairement non exécutés.

## Version et rollback vérifiés

Version finale de l'alias MLflow production: `4`, run `dbb9157f6389450ea72f3199d362dbb1`, décision `ACCEPT`, commit source `3529ed4ff62eef41d631a6156076e7d1ea4a3468`. Les alias `candidate`, `staging` et `production` ont été relus sur la base MLflow locale et pointent tous sur v4. Les modèles v3 (`4019d6f538a34daea67eea1f053be497`) et v4 sont READY, leurs chemins d'artefacts existent et `load_model` réussit.

Le rollback exécuté pendant cette reprise a utilisé les images réelles `mlops-california-housing-api:3-3529ed4ff62e` et `:4-3529ed4ff62e`. La version 3 était `READY`, `ACCEPT`, antérieure à v4 et ses artefacts chargeaient depuis le conteneur. Staging v3 puis production v3 ont servi la version 3 et passé le smoke test. Staging v4 a ensuite été vérifié, puis production v4 restaurée et vérifiée avec le tag d'image v4. À la fin, candidate, staging et production pointent sur v4. Les versions 1 et 2 n'ont pas été utilisées.

La correction du Makefile est testée: `promote-production` prend maintenant le numéro d'image de l'alias `candidate`, pas l'alias `production` susceptible d'être encore sur la version précédente. La dry-run a montré `MODEL_VERSION=4`; la vérification d'exécution a confirmé l'image et le label OCI v4.

Le run ML local v4 porte `git_dirty: true`; son commit de référence est le HEAD conservé ci-dessus. Les runs GitHub de la révision finale restent à déclencher par le responsable après commit/push.

Commande reproductible de rollback sur ce registre:

```bash
make rollback-production ROLLBACK_VERSION=3
```

Le helper vérifie `ACCEPT`, `READY`, les métadonnées de traçabilité, l'existence et le chargement des artefacts, la version staging, l'antériorité par rapport à la production et le smoke test avant de déplacer l'alias production.

## Preuves locales

Les preuves réelles horodatées sont sous `evidence/phase2/`, notamment:

- Docker: `docker/image-build-20261203.log`, `docker/compose-serve-20261203.log`, `docker/container-api-final-smoke-20261203.json`, `docker/mlflow-container-access-20261203.json` et healthchecks finaux.
- CI: `ci/clean-runner-20261203.log`, `ci/gate-degraded-20261203.json` et `tests/pytest-final-20261203.log`.
- Pipeline: `pipeline-replay-20261203.log`; les rapports remplacés ont été conservés dans `pipeline-replay/prior-reports/`.
- Docker de cette reprise: `docker/build-resume-20261203.log`, `docker/build-v3-resume-20261203.log`, `docker/mlflow-pull-attempt3-20261203.log`, `docker/compose-start-final-20261203.log` et `docker/runtime-validation-final-20261203.log`.
- Déploiement/rollback de cette reprise: `deployment/rollback-tagged-runtime-20261203.log` et `deployment/production-image-tag-verified-20261203.log`.
- Validation de code: `resume/validation-reprise-20261203-2227.log` et `resume/validation-post-make-fix-20261203.log`.

Ces exécutions locales ne constituent pas des runs GitHub Actions. Aucun résultat distant n'est inventé.

## Déclencher les scénarios GitHub après le commit

1. Après votre commit, pousser la branche:

   ```bash
   git push origin feat/etu1-phase2
   ```

   Le push déclenche le workflow vert. Dans **Actions → Phase 2 CI**, vérifier les étapes lint, pipeline, quality gate nominale, pytest/couverture, export OpenAPI et Docker build.

2. Déclencher le scénario rouge, sans changer de branche:

   ```bash
   gh workflow run ci.yml --ref feat/etu1-phase2 -f gate_scenario=degraded
   gh run list --workflow ci.yml --branch feat/etu1-phase2 --limit 5
   ```

   Ou dans GitHub: **Actions → Phase 2 CI → Run workflow → `feat/etu1-phase2` → `degraded`**. Vérifier le rapport `REJECT`, l'étape d'échec intentionnel et l'artefact `phase2-ci-reports`. Ce scénario est rouge par conception; le scénario nominal reste vert.

## Captures d'écran à réaliser

Enregistrer les captures sous `evidence/phase2/captures/`. Les commandes ci-dessous sont à lancer dans un terminal ouvert à la racine du dépôt; pour GitHub, capturer les pages/actions indiquées après le push.

| Fichier | Contenu à capturer | Commande exacte / emplacement |
|---|---|---|
| `B4-01-docker-context-versions.png` | Contexte WSL actif, versions du client/serveur et Compose | WSL Ubuntu, racine du dépôt: `docker context show; docker version; docker compose version` |
| `B4-02-compose-health.png` | MLflow et API `healthy`, ports 5000/8000 | WSL Ubuntu: `docker compose ps --all` |
| `B4-03-api-production-v4.png` | Quatre endpoints HTTP 200 et version v4 réellement servie | WSL Ubuntu: `.venv/bin/python scripts/smoke_api.py --base-url http://127.0.0.1:8000 --expected-alias production` |
| `B4-04-mlflow-artifacts-container.png` | Alias v4 et artefacts v3/v4 chargeables depuis l'API | WSL Ubuntu: `tail -n 36 evidence/phase2/docker/runtime-validation-final-20261203.log` |
| `B5-01-local-validation.png` | Lint PASS, 22 tests PASS, couverture 57%, compile PASS | WSL Ubuntu: `grep -E '== make |All checks passed|22 passed|TOTAL +671|VALIDATION_POST_FIX_EXIT' evidence/phase2/resume/validation-post-make-fix-20261203.log` |
| `B5-02-ci-green-run.png` | Run GitHub Actions nominal vert après le commit/push du responsable | GitHub **Actions → Phase 2 CI → run déclenché par le push**, statut vert |
| `B5-03-ci-green-steps.png` | Lint, pipeline/gate ACCEPT, tests/couverture et build Docker | Dans le run vert, développer chaque étape |
| `B5-04-ci-red-gate.png` | Rapport du scénario dégradé REJECT | Après le push: lancer `gh workflow run ci.yml --ref feat/etu1-phase2 -f gate_scenario=degraded`; afficher `Generate degraded gate scenario` |
| `B5-05-ci-red-run.png` | Run dégradé rouge sur l'échec attendu | Même run GitHub, étape `Fail workflow for the red scenario` |
| `B5-06-ci-red-artifact.png` | Artefact de preuve du run rouge | Page du run → **Artifacts → phase2-ci-reports** |
| `B6-01-staging-v4.png` | Staging v4 ACCEPT, quatre routes HTTP 200 | WSL Ubuntu: `grep -A 75 '== Staging smoke/version check ==' evidence/phase2/deployment/production-image-tag-verified-20261203.log` |
| `B6-02-rollback-production-v3.png` | Rollback v3 avec image v3, alias production v3 et smoke réussi | WSL Ubuntu: `grep -E 'Rollback production|MODEL_VERSION=3 MLFLOW_MODEL_ALIAS=|model_version.*3|active_version.*3|active_alias.*production|quality_gate_decision.*ACCEPT|rollback.*true|ROLLBACK_EXIT=0' evidence/phase2/deployment/rollback-tagged-runtime-20261203.log` |
| `B6-03-production-restored-v4.png` | Image/tag v4, aliases v4, endpoints HTTP 200 | WSL Ubuntu: `grep -E 'Running container image labels|image=|Final aliases|candidate|model_version|active_version|active_alias|quality_gate_decision|status.*200' evidence/phase2/deployment/production-image-tag-verified-20261203.log` |
| `B7-01-handoff-gate2.png` | Handoff Gate 2, état final et actions humaines restantes | Ouvrir `docs/handoff/gate-2.md` dans VS Code |
| `B7-02-head-preserved.png` | HEAD initial conservé, branche inchangée et worktree non commité | WSL Ubuntu: `git status --short --branch; git rev-parse HEAD; git branch --show-current` |

Les captures GitHub restent à faire après le commit/push du responsable; aucun run distant n'est déclaré. Les preuves textuelles de cette validation locale sont déjà conservées sous `evidence/phase2/`.
