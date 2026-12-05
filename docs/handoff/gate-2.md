# Handoff — Gate 2

## Bilan technique

- [x] Pipeline phase 1 rejoué: ingestion vérifiée, splits 14 448 / 3 096 / 3 096, qualité PASS, entraînement et gate ACCEPT.
- [x] Modèle MLflow enregistré: version 4, run `dbb9157f6389450ea72f3199d362dbb1`; métadonnées data SHA-256, commit et ACCEPT cohérentes.
- [x] B1–B3 conservés comme validés; aucune reprise du pipeline ni des étapes déjà attestées. Le registre est resté sur v4 ACCEPT.
- [x] B4 vérifié dans WSL Ubuntu avec le contexte Docker natif `default` (`unix:///var/run/docker.sock`), client/serveur 29.1.3 et Compose 2.40.3. Les images API v3/v4 et MLflow ont été préparées sans nettoyage; Compose a démarré les deux services sans rebuild.
- [x] B4: les conteneurs API et MLflow sont `healthy`; `/health`, `/predict`, `/model-info` et `/metrics` ont tous répondu HTTP 200 et l'API a servi la version 4 en production.
- [x] B4: depuis le conteneur API, les trois alias étaient v4 et les artefacts v3/v4 existaient et se chargeaient. C: avait 9,1 Go libres au contrôle final; WSL `/` 941 Go.
- [x] B5 local: lint réussi, 22 tests réussis, couverture 57%, compilation réussie. La validation CI locale en checkout propre et le scénario REJECT sont conservés dans les preuves locales, séparément des résultats GitHub.
- [x] B6: staging v4 vérifié, rollback réel avec tags v4→v3 effectué, staging et production v3 smoke-testés, puis staging et production restaurés sur v4. Tous les alias sont v4 à la fin.
- [x] B6: le contrôle a révélé que `promote-production` pouvait réutiliser le numéro de version de production antérieur pour étiqueter l'image. Le Makefile lit maintenant la version candidate avant le déploiement; le test réel confirme l'image `mlops-california-housing-api:4-3529ed4ff62e` et le modèle servi v4.
- [x] Documentation, matrice des preuves et journal des décisions actualisés.
- [x] CI GitHub nominal — Phase 2 CI #1: push sur `feat/etu1-phase2`, commit `9db5fb5`, Success en 3 min 6 s; Quality Gate ACCEPT, lint, pipeline, tests, export OpenAPI et build Docker réussis; artefact `phase2-ci-reports` généré.
- [x] CI GitHub dégradée — Phase 2 CI #2: branche temporaire `test/phase2-degraded`, commit `76f3bc5`, Failure attendu en 1 min 27 s. La génération dégradée a réussi et produit REJECT; `Fail workflow for the red scenario` a échoué volontairement avec `Intentional CI failure: degraded scenario correctly produced REJECT` (code 1); artefact `phase2-ci-reports` généré (145 KB).
- [x] Le scénario dégradé a été déclenché automatiquement par push sur la branche temporaire `test/phase2-degraded`; ne pas fusionner cette branche dans `main`.
- [x] Avertissement non bloquant GitHub concernant la dépréciation de Node.js 20: les actions ont été exécutées avec Node.js 24 et le run nominal est resté Success.
- [x] Validation indépendante de Gate 1 et Gate 2 réalisée le 05/12/2026 par Oumaima EL ANSARI sur un clone vierge au tag `gate-2-ok`; observations et preuves consignées dans la PR #3 et `evidence/phase3/`.
- [x] Pull Request #2 fusionnée et tag `gate-2-ok` posé (commit `07757e2`).
- [x] Commit et push de phase 2 réalisés par la responsable du projet. Aucune opération Git n'a été faite pendant cette actualisation documentaire.

## Version et rollback vérifiés

Version finale de l'alias MLflow production: `4`, run `dbb9157f6389450ea72f3199d362dbb1`, décision `ACCEPT`, commit source `3529ed4ff62eef41d631a6156076e7d1ea4a3468`. Les alias `candidate`, `staging` et `production` ont été relus sur la base MLflow locale et pointent tous sur v4. Les modèles v3 (`4019d6f538a34daea67eea1f053be497`) et v4 sont READY, leurs chemins d'artefacts existent et `load_model` réussit.

Le rollback exécuté pendant cette reprise a utilisé les images réelles `mlops-california-housing-api:3-3529ed4ff62e` et `:4-3529ed4ff62e`. La version 3 était `READY`, `ACCEPT`, antérieure à v4 et ses artefacts chargeaient depuis le conteneur. Staging v3 puis production v3 ont servi la version 3 et passé le smoke test. Staging v4 a ensuite été vérifié, puis production v4 restaurée et vérifiée avec le tag d'image v4. À la fin, candidate, staging et production pointent sur v4. Les versions 1 et 2 n'ont pas été utilisées.

La correction du Makefile est testée: `promote-production` prend maintenant le numéro d'image de l'alias `candidate`, pas l'alias `production` susceptible d'être encore sur la version précédente. La dry-run a montré `MODEL_VERSION=4`; la vérification d'exécution a confirmé l'image et le label OCI v4.

Le run ML local v4 porte `git_dirty: true`; son commit source reste `3529ed4ff62eef41d631a6156076e7d1ea4a3468`. Ce commit source du modèle est antérieur et distinct du commit de phase 2 `9db5fb5`. Les résultats CI GitHub ci-dessous sont des preuves distantes distinctes des logs locaux conservés sous `evidence/phase2/`.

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

## Résultats CI GitHub

| Workflow | Branche / commit | Résultat et vérifications |
|---|---|---|
| Phase 2 CI #1 | `feat/etu1-phase2` / `9db5fb5` | Déclenchement automatique par push; Success, 3 min 6 s; Quality Gate nominal ACCEPT; lint, pipeline, tests, export OpenAPI et build Docker réussis; artefact `phase2-ci-reports` généré. |
| Phase 2 CI #2 | `test/phase2-degraded` / `76f3bc5` | Déclenchement automatique par push; Failure attendu, 1 min 27 s; génération dégradée réussie, Quality Gate REJECT, échec volontaire `Fail workflow for the red scenario`, message `Intentional CI failure: degraded scenario correctly produced REJECT`, code 1; artefact `phase2-ci-reports` de 145 KB généré malgré l'échec. Ne pas fusionner cette branche temporaire dans `main`. |

GitHub a signalé la dépréciation de Node.js 20 pour certaines actions, mais les actions ont été exécutées avec Node.js 24 et cela n'a pas bloqué le run nominal. Aucun identifiant de run supplémentaire n'est consigné faute d'information fournie.

Les logs et résultats CI locaux restent conservés dans `evidence/phase2/ci/`, `evidence/phase2/tests/` et `evidence/phase2/resume/`; ils ne remplacent pas les runs GitHub ci-dessus. Les preuves historiques du modèle v4, dont le commit source `3529ed4ff62eef41d631a6156076e7d1ea4a3468` et `git_dirty: true`, sont conservées.

## Captures d'écran

Les captures d'écran de la phase 2 sont conservées par la responsable du projet dans un dossier externe au dépôt. Elles ne sont ni copiées dans ce dépôt ni référencées par un chemin ou un lien GitHub dans ce handoff.

## Signatures

| Champ | Valeur |
|---|---|
| Responsable du projet | Aya ESOUBAI |
| Rôle de la responsable | responsable des phases 1 et 2 |
| Date de signature de la responsable | 05/12/2026 |
| Commit Gate 2 de la responsable | `07757e2862d831f209079369890b8783dac966ee` |
| Validateur indépendant | Oumaima EL ANSARI |
| Date de validation indépendante | 05/12/2026 |
| Observations | Voir « Observations de la validation indépendante » ci-dessous |
| Signature de la responsable | Aya ESOUBAI — 05/12/2026 — commit 07757e2 |
| Signature du validateur indépendant | Oumaima EL ANSARI — 05/12/2026 — commit 07757e2 |

La validation indépendante a été réalisée le 05/12/2026 sur un clone vierge au tag `gate-2-ok` (WSL Ubuntu, Docker 29.2.0). Preuves : `evidence/phase3/`.

La validation humaine a été effectuée après la création du tag `gate-2-ok`; la signature indépendante est donc a posteriori. Le tag `gate-2-ok` correspond au commit `07757e2862d831f209079369890b8783dac966ee`.

## Fonctionnalités validées et améliorations restantes

Les contrôles listés comme réussis dans le bilan technique, ainsi que le parcours indépendant (pipeline, tests, Docker, API, promotion en production et alias), sont les fonctionnalités et vérifications validées. Les observations ci-dessous sont les limites et améliorations restantes relevées par la binôme; elles ne sont pas présentées comme des fonctionnalités déjà corrigées.

## Observations de la validation indépendante

Résultat consigné par la binôme : Gate 2 validée, avec les observations suivantes.

1. Fins de ligne : le clone Windows a converti `data/raw/california_housing.csv` en CRLF et le contrôle d'intégrité a bloqué `make pipeline` (hash obtenu 7192af0b…, attendu 94ef369b…). Corrigé avec `core.autocrlf=false` puis `git reset --hard`. Recommandation : ajouter `*.csv text eol=lf` dans `.gitattributes`.
2. Réseau lent : le téléchargement de l'image MLflow et le `pip install` du Dockerfile ont échoué (EOF, ReadTimeoutError) puis réussi au nouvel essai. Recommandation : `--default-timeout=120 --retries 10` à la ligne 19 du Dockerfile.
3. Registre : `mlflow.db` n'est pas versionné ; sur machine propre le modèle est enregistré en v1 (et non v4). Même gate ACCEPT, mêmes seuils.
4. `/model-info` : `registered_date` et `training_date` valent `null`, alors que le guide demande la date.
5. `/metrics` : les requêtes rejetées en 422 ne sont pas comptées, et les compteurs repartent de zéro à chaque redémarrage du conteneur. À traiter en phase 3.
6. Le tag `gate-2-ok` a été posé avant cette validation : la signature est donc a posteriori.
7. README partiellement obsolète (références à la Phase 1 et à la branche `feat/etu1-phase2`).
8. Tests : 22 passés, couverture 57 % (faible sur `train.py` 28 % et `model_registry.py` 34 %).
9. Le rapport REJECT (`gate_decision_reject.json`) date du 02/12 (commit 684a929) : preuve de la responsable, non rejouée ici.
10. Le cadrage parle d'un « intervalle de départ », mais l'API renvoie une valeur unique.
11. L'objectif de latence (≤ 200 ms) n'est mesuré nulle part.
12. 3 avertissements non bloquants de valeurs extrêmes (AveRooms 9, AveOccup 10, Population 2), cohérents avec les pièges connus du guide.
13. `make pipeline` régénère les fichiers suivis de `reports/` ; ces exécutions locales n'ont volontairement pas été committées pour préserver les preuves des phases 1 et 2.
