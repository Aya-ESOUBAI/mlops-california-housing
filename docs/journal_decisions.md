# Journal des décisions

| Date | Décision | Justification | Alternative écartée | Preuve |
|---|---|---|---|---|
| 02/12/2026 | Sujet California Housing proposé | Problème de régression réaliste et données publiques | Classification | Cadrage métier |
| 02/12/2026 | Utilisation de Scikit-learn | Modèles simples et reproductibles | Deep Learning | Pipeline ML |
| 02/12/2026 | Utilisation de MLflow | Traçabilité des expériences et versionnement | Suivi manuel | Registre MLflow |
| 02/12/2026 | Répartition des phases 1 et 2 au même membre | Organisation interne du groupe | Répartition initiale du guide | Validation du groupe |
| 02/12/2026 | Définition des critères de succès A1 | MAE ≤ 0,45, R² ≥ 0,70, non-régression limitée à 0,02 et écart inter-sous-groupes limité à 0,15 | Adoption de seuils sans justification métier | docs/cadrage_metier.md |
| 02/12/2026 | Split reproductible 70/15/15 avec graine 42 | Évite le mélange aléatoire non contrôlé et réserve test et validation avant entraînement | Split unique 80/20 ou séparation après prétraitement | src/data/prepare.py |
| 02/12/2026 | Validation des données avec erreurs bloquantes et avertissements | Les anomalies extrêmes valides sont conservées mais signalées, tandis que les colonnes, types, valeurs infinies ou bornes impossibles bloquent | Suppression arbitraire des observations extrêmes | src/data/validate.py |
| 02/12/2026 | Random Forest retenu comme candidat A4 | Meilleure MAE de validation parmi les trois modèles réels comparés | Modèle complexe sans comparaison ou choix basé sur le test | reports/model_comparison.json |
| 02/12/2026 | Quality gate avec absence initiale de production | Le premier modèle est évalué sans règle de non-régression; les versions suivantes compareront avec la production | Inventer un modèle de production | src/gate/quality_gate.py |
| 02/12/2026 | Validation finale de la Gate 1 | Pipeline complet, 7 tests et preuves réelles vérifiés | Déclarer la Gate 1 validée sans exécution complète | docs/handoff/gate-1.md |
| 03/12/2026 | Ajout du registre MLflow SQLite | Backend compatible avec MLflow Model Registry et persistant avec les artefacts | Registre fictif ou modèle démonstratif | src/registry/model_registry.py |
| 03/12/2026 | Promotion soumise à ACCEPT et smoke test | Évite la promotion d'un modèle rejeté ou incohérent | Promotion automatique sans contrôle | scripts/promote_model.py |
| 03/12/2026 | API FastAPI avec modèle chargé au démarrage | Limite les chargements et expose les quatre surfaces demandées | Chargement du modèle à chaque requête | src/serving/app.py |
| 03/12/2026 | Docker Compose avec services MLflow et API | Fournit une reproduction locale des artefacts et du registre | Dépendance non persistante à des chemins locaux | Dockerfile, docker-compose.yml |
| 03/12/2026 | Assistance IA documentée | Le code est produit avec une assistance IA mais toutes les validations restent exécutées localement | Présenter les sorties IA comme preuves humaines | Ce journal |
| 03/12/2026 | Réparation portable du registre MLflow après déplacement/renommage du projet | L'expérience persistait des URI d'artefacts locales absolues; l'alias de production visait la version 2 dont le dossier d'artefacts n'existait plus, alors qu'un run ACCEPT plus récent avait des artefacts sans être enregistré. Les URI locales sont maintenant résolues relativement au dépôt, l'enregistrement est inclus dans `make pipeline`, et chargement/promotion exigent un run ACCEPT avec artefacts accessibles. | Réécrire ou supprimer les anciens runs, artefacts ou la base MLflow | evidence/phase2/pipeline-recovery.log, model-registry/register-recovery.log, api/recovery-production-smoke.json |
| 03/12/2026 | Tests API isolés du registre persistant de développement | Les tests créent leur propre store MLflow temporaire et un modèle réel, afin qu'une base locale préinitialisée ne soit pas un prérequis | Modifier les assertions ou se reposer sur les alias locaux existants | evidence/phase2/tests/recovery-test.log |
| 03/12/2026 | Préserver la version 3 ACCEPT comme candidate/staging/production après smoke réussi | Les trois alias pointent vers le run `4019d6f538a34daea67eea1f053be497`; production a été promue après smoke staging réussi puis revalidée | Retirer/écraser les versions historiques | evidence/phase2/deployment/promote-production-recovery.json, api/recovery-production-smoke.json |
| 03/12/2026 | Reporter la validation Docker après erreur du daemon local | `docker version` a renvoyé HTTP 500 depuis `/var/run/docker.sock`; une nouvelle construction ou validation Compose n'est donc pas démontrée | Déclarer le packaging valide sur la seule base d'anciennes preuves | Sortie réelle de `docker version`, Gate 2 handoff |
| 03/12/2026 | Valider Docker après rétablissement de WSL | L'image a été construite, MLflow et l'API sont healthy, l'API charge le modèle ACCEPT depuis le registre et les quatre endpoints ont répondu 200 | Considérer le build historique comme une preuve suffisante | evidence/phase2/docker/image-build-20261203.log, container-api-final-smoke-20261203.json |
| 03/12/2026 | Exécuter le workflow CI depuis un environnement propre | GitHub Actions doit créer le `.venv` utilisé par Make; le scénario dégradé doit vérifier REJECT sans écraser la décision nominale puis échouer explicitement | Dépendre d'un `.venv` préexistant ou déclarer un rejet attendu comme run vert | evidence/phase2/ci/clean-runner-20261203.log |
| 03/12/2026 | Ajouter un rollback explicite par version staging ACCEPT | La version cible doit être antérieure à la production, READY, traçable, chargeable et smoke-testée en staging avant le changement d'alias production | Déplacer directement l'alias sans valider le modèle cible ou ses artefacts | evidence/phase2/deployment/rollback-v3-verified-20261203.log |
| 03/12/2026 | Propager les mêmes tags d'image dans les cibles de déploiement Make | Une première promotion a tenté l'image `unknown-unknown`; les appels Compose de promotion/rollback propagent maintenant `GIT_COMMIT` et `MODEL_VERSION` | Redémarrer une image locale sous une étiquette différente de `make serve` | evidence/phase2/deployment/production-restore-v4-20261203.log |
| 03/12/2026 | Préserver les rapports avant le rejeu du pipeline | Le pipeline complet a produit un nouveau run ACCEPT (v4); les rapports de départ ont été copiés avant régénération et les runs/artéfacts MLflow n'ont pas été supprimés | Remplacer les seules traces des résultats précédents | evidence/phase2/pipeline-replay/prior-reports/, pipeline-replay-20261203.log |
| 03/12/2026 | Conserver le HEAD de départ et signaler l'état non commité du run local | Le modèle v4 référence le HEAD initial et son rapport indique `git_dirty: true`; la validation GitHub sur le commit final reste distincte et nécessaire | Commit automatique ou présenter le pipeline local comme run GitHub | reports/gate_decision.json, docs/handoff/gate-2.md |
| 03/12/2026 | Suspendre la revalidation Docker taguée après une erreur de stockage | L'export de l'image v3 a échoué avec `input/output error` dans containerd puis SIGBUS; après l'échec, les probes Docker/API ont expiré et le disque C: ne disposait que de 26 341 376 octets libres. L'alias staging a été restauré sur v4; aucun nettoyage destructif ni fausse preuve n'a été effectué. Libérer de l'espace, redémarrer Docker Desktop et reprendre les probes ainsi que le cycle rollback | Déclarer la revalidation finale réussie ou supprimer des preuves/données sans autorisation | evidence/phase2/deployment/rollback-v3-tagged-20261203.log, docs/handoff/gate-2.md |
| 03/12/2026 | Suspendre la reprise Docker faute d'accès au daemon malgré l'espace libéré | À 14:16 UTC, C: disposait de 1 815 703 552 octets libres et WSL de 947G; le client et Compose répondaient, mais le daemon renvoyait HTTP 500 ou expirait. `com.docker.service` était arrêté et Start-Service a échoué faute de privilèges. Les alias MLflow étaient v4, les artefacts v3/v4 chargeables et lint/tests/compile réussis; le rollback tagué et les endpoints n'ont pas pu être revalidés. Aucune reconstruction ni suppression | Continuer le déploiement malgré un daemon non vérifié ou présenter des probes échouées comme succès | evidence/phase2/resume/docker-recovery-20261203-1416.log |
| 03/12/2026 | Maintenir le blocage Docker après recheck | Après confirmation de reprise, C: disposait d'environ 1.82 Go, mais Windows `docker info` expirait et WSL affichait uniquement le client (29.1.3, contexte `default`) avant timeout 124; Compose et les cinq probes HTTP restaient injoignables. Aucun rollback, restauration, build ou smoke test n'est déclaré pour ce nouvel essai | Interpréter la confirmation de redémarrage comme preuve que le daemon répond ou poursuivre un déploiement non vérifiable | evidence/phase2/resume/docker-recheck-20261203-1420.log |
| 03/12/2026 | Reprendre B4/B6 dans le moteur Docker natif WSL et garder les artefacts | Le contexte `default` répondait sur `/var/run/docker.sock`; les images API v3/v4 et MLflow ont été préparées sans supprimer les données existantes. Les deux services Compose sont healthy, les quatre routes passent, le rollback v4→v3 avec image taguée est smoke-testé, puis staging/production ont été restaurés sur v4. L'espace C: final reste à 9,1 Go | Supposer Docker Desktop actif, ou traiter les anciennes preuves d'échec comme état final | evidence/phase2/docker/runtime-validation-final-20261203.log, evidence/phase2/deployment/rollback-tagged-runtime-20261203.log, evidence/phase2/deployment/production-image-tag-verified-20261203.log |
| 03/12/2026 | Dériver le tag d'image de promotion production depuis l'alias candidate | Après un rollback, la version de production antérieure pouvait être évaluée avant que la promotion modifie l'alias, lançant l'image avec un tag décalé de la version servie. La cible Make utilise désormais la version candidate et le déploiement vérifié est bien `:4-3529ed4ff62e` | Déduire l'image v4 du seul alias production, potentiellement encore positionné sur v3 | Makefile; evidence/phase2/deployment/production-image-tag-verified-20261203.log |
| 03/12/2026 | Revalider localement sans action Git distante | Après le correctif Make, lint, 22 tests (57% de couverture) et compile réussissent; le HEAD reste `3529ed4ff62eef41d631a6156076e7d1ea4a3468` sur `feat/etu1-phase2` | Commit/push automatique ou présenter un run CI distant non exécuté | evidence/phase2/resume/validation-post-make-fix-20261203.log |
| 03/12/2026 | Consigner les résultats CI GitHub de la Phase 2 | Phase 2 CI #1 sur `feat/etu1-phase2` (`9db5fb5`) est Success en 3 min 6 s avec gate ACCEPT et artefact `phase2-ci-reports`. Phase 2 CI #2 sur `test/phase2-degraded` (`76f3bc5`) est Failure attendu en 1 min 27 s: gate REJECT, échec intentionnel code 1 avec le message attendu, artefact `phase2-ci-reports` de 145 KB | Confondre l'échec dégradé attendu avec un défaut du run nominal ou assimiler des preuves locales aux runs distants | Résultats communiqués par la responsable; captures d'écran conservées hors dépôt |
| 03/12/2026 | Utiliser une branche temporaire uniquement pour le dispatch dégradé | GitHub Actions exige que le workflow existe sur la branche par défaut pour permettre `workflow_dispatch`; le dispatch dégradé a donc utilisé `test/phase2-degraded`. Cette branche de test ne doit pas être fusionnée dans `main` | Fusionner la branche temporaire ou affirmer que le run dégradé provient de `feat/etu1-phase2` | Phase 2 CI #2, commit `76f3bc5`; résultat communiqué par la responsable |
| 03/12/2026 | Maintenir la validation humaine Gate 2 comme étape distincte | Les runs CI réussis selon leurs critères ne remplacent pas la validation indépendante, les observations et signatures humaines. La responsable conserve les captures dans un dossier externe au dépôt | Considérer le statut CI comme une signature de gate ou inventer un emplacement de captures | docs/handoff/gate-2.md, docs/matrice_preuves.md |
| 05/12/2026 | Valider la Gate 2 sur clone vierge (étudiante 2) | Pipeline, tests, Docker, API (200 et 422), promotion en production et alias vérifiés; écarts consignés dans gate-2.md | Signer sans rejouer le parcours | evidence/phase3/ |
## 2026-12-06 : Grafana non démarré, Prometheus comme tableau de bord (C1)
- Décision : tableau de bord remplacé par Prometheus (cibles, requêtes PromQL) et par /metrics.
- Le dashboard Grafana est configuré et provisionné dans `monitoring/grafana/`, mais le conteneur n'a pas démarré (état Created).
- Raison : le conteneur Grafana est resté à l'état « Created » (port 3000 inaccessible).
- Alternative écartée : dépannage prolongé de Grafana (hors périmètre du guide).
- Preuves : captures 13 à 16 dans evidence/.
- À déclarer comme limite en soutenance.
- Mise à jour du 2026-12-07 : Grafana démarre sur le port 3001 (voir l'entrée du 2026-12-07 ci-dessous). Cette limite n'est plus à déclarer.

## 2026-12-06 : seuil d'alerte de latence p95
- Décision : alerte si p95 de /predict > 200 ms.
- Raison : p95 observé en charge normale de 64 ms (p50 40 ms, n = 2000 prédictions du journal), soit une marge d'environ 3x. Une valeur isolée à 3,4 s (probable chargement à froid) n'affecte pas le p95.
- Alternative écartée : seuil plus serré (100 ms), risque de fausses alertes sur WSL.
- Preuve : logs/predictions.jsonl, capture 17-prometheus-latence.png.

## 2026-12-07 : durcissement de pip dans le Dockerfile
- Décision : `pip install` avec délai et nombre d'essais augmentés.
- Raison : ReadTimeoutError sur files.pythonhosted.org pendant le build (réseau instable sous WSL).
- Alternative écartée : changer de miroir de paquets.
- Preuve : `git diff` du Dockerfile, build réussi au second essai.

## 2026-12-07 : rapports commités et registre local
- Constat : le registre local contient le run dffa616c (pipeline du 2026-12-05), alors que les rapports commités dans reports/ viennent du run dbb9157f (2026-12-03). Les deux décisions sont ACCEPT.
- Décision : ne pas commiter les rapports régénérés, pour conserver les preuves des phases 1 et 2.
- Raison : sur une machine propre, `make pipeline` régénère rapports et registre ensemble, donc la traçabilité y est cohérente.
- Limite : le lien décision de gate, run et modèle du registre local n'est pas identique aux rapports commités.

## 2026-12-06 : métriques Prometheus écrites sans bibliothèque cliente (C1)
- Décision : le format texte Prometheus est produit par `src/monitoring/metrics.py`, sans `prometheus_client`.
- Raison : ajouter une dépendance à `requirements.txt` force un nouveau `pip install` complet dans l'image (15 à 20 minutes sur le réseau disponible, avec des coupures déjà observées) ; le besoin se limite à des compteurs et des histogrammes.
- Alternative écartée : `prometheus_client` (plus complet, mais coût de build et dépendance supplémentaire).
- Limite : compteurs en mémoire, remis à zéro à chaque redémarrage du conteneur ; le journal `logs/predictions.jsonl` reste la source durable.
- Preuve : src/monitoring/metrics.py, tests/test_monitoring.py, capture 13.

## 2026-12-07 : détection de dérive par PSI et KS, scénario dégradé (C2)
- Décision : PSI par déciles de la distribution de référence (seuil 0,2) et test de Kolmogorov–Smirnov par variable ; scénario dégradé = MedInc multiplié par 1,3 et environ 5 % de requêtes invalides. L'alerte repose sur le PSI ; le KS est rapporté à titre complémentaire.
- Raison : les déciles rendent le PSI peu sensible aux valeurs extrêmes d'AveRooms, AveOccup et Population signalées par la validation des données ; +30 % de MedInc reprend le scénario du guide.
- Alternative écartée : Evidently (dépendance lourde) ; un seuil de PSI plus bas (fausses alertes).
- Preuve : src/monitoring/drift.py, reports/drift_report_stable.json (PSI MedInc 0,0182), reports/drift_report_degraded.json (0,2805, puis 0,3016 chez l'étudiante 1), captures 19 et 20.

## 2026-12-07 : Grafana démarré sur le port 3001 (remplace l'entrée du 2026-12-06)
- Décision : exposer Grafana sur le port 3001 au lieu de 3000.
- Raison : le port 3000 était indisponible côté Windows (erreur Docker 500) ; après le changement, le conteneur démarre et le tableau de bord s'affiche.
- Correction liée : les panneaux 4xx, 5xx et champs manquants utilisent le cumul depuis le démarrage, car `increase()` sous-estimait les compteurs (8,46 affiché pour 13 requêtes rejetées).
- Alternative écartée : libérer ou reconfigurer le port 3000 de Windows.
- Preuve : docker-compose.yml, monitoring/grafana/dashboards/housing.json, captures 21a et 21b dans evidence/phase3/.

## 2026-12-07 : validation de la Gate 3 et droits de logs/
- Décision : Gate 3 signée par les deux étudiantes au commit 6817f45.
- Constat : l'étudiante 1 a trouvé que l'API non-root ne pouvait pas écrire dans logs/ (UID 100 contre UID 1000, droits 755) ; corrigé par `chmod a+rwx logs` dans `make serve` et `make monitor-up`.
- Alternative écartée : volume nommé Docker, car `drift` lit le journal sur l'hôte.
- Limite : droits 777, acceptables en démo locale mais pas en production.
- Preuve : docs/handoff/gate-3.md, commit 6817f45.

## 2026-12-08 : tag gate-3-ok reposé après le merge
- Constat : un premier tag gate-3-ok avait été posé sur 69ff60d (merge de la PR #3, antérieur à la phase 3), avant le merge de la PR #5.
- Décision : supprimer ce tag (local et distant), puis le reposer sur ac82040 (merge de la PR #5) après vérification.
- Raison : un tag de passage de relais doit pointer sur un commit qui contient le travail validé.
- Preuve : `git show gate-3-ok`, `git ls-remote --tags origin`.

## 2026-12-08 : contrat de l'endpoint POST /feedback (C4)
- Décision : prediction_id obligatoire et connu du journal (404 sinon), un seul retour par prediction_id (409 sinon), valeur réelle entre 0 (exclu) et 50 dans la même unité que la prédiction, erreur d'écriture renvoyée en 503.
- Raison : éviter les retours orphelins et le double comptage dans le calcul de la performance réelle ; une prédiction perdue dans le journal ne casse pas le service, mais un retour perdu fausserait la mesure, donc l'échec doit être visible.
- Alternative écartée : accepter tout prediction_id et laisser le script de performance trier (le client ne saurait pas que son retour est inutilisable).
- Limite : la vérification relit le journal à chaque retour, acceptable à cette échelle, à remplacer par une base de données au-delà.
- Preuve : src/monitoring/feedback_log.py, tests/test_feedback.py, evidence/phase4/.

## 2026-12-08 : erreurs d'écriture du journal des prédictions journalisées (retour de validation)
- Constat : lors de la validation de la Gate 3, l'étudiante 1 a signalé que l'échec d'écriture de `logs/predictions.jsonl` n'était visible que dans le compteur `housing_prediction_log_errors_total`.
- Décision : journaliser l'erreur (`logger.error`) en plus du compteur ; la prédiction continue de réussir.
- Raison : un opérateur qui lit les logs du conteneur doit voir la cause (droits, disque plein) sans consulter les métriques.
- Preuve : tests/test_prediction_log_errors.py.

## 2026-12-10 : calcul de la performance réelle à partir des retours (C4)
- Décision : jointure du journal des prédictions et du journal des retours sur prediction_id, MAE, RMSE, R² et biais par version du modèle ; alerte si MAE > 0,45 ou R² < 0,70 (seuils du cadrage), au moins 30 paires pour évaluer une version ; option --last pour ne mesurer que la fenêtre récente.
- Raison : relier la décision opérationnelle « ré-entraîner ou revenir en arrière » à une mesure réelle ; la fenêtre récente évite que d'anciens retours masquent un décrochage.
- Alternative écartée : calcul sur toutes les paires sans fenêtre (dilue un décrochage récent).
- Limite : les retours sont simulés à partir du jeu de test (déjà utilisé par la quality gate, mais jamais pour l'entraînement) ; le mode market-shift multiplie les prix réels par 1,3.
- Preuve : src/monitoring/performance.py, src/monitoring/simulate_feedback.py, tests/test_performance.py, reports/performance_reelle_stable.json et reports/performance_reelle_shift.json, captures 02 et 03.

## 2026-12-10 : règle de non-régression réelle dans la quality gate (C4, C5)
- Constat : la règle production_non_regression était codée en dur à « passée » (aucune comparaison réelle), et le scénario REJECT de la phase 1 écrase les métriques observées par des valeurs fixes (cas simulé).
- Décision : comparer la MAE de test du candidat à celle de la version en production (tag `mae` du registre) ; REJECT si la dégradation dépasse max_mae_degradation (0,02). Sans version en production, la règle reste « passée » avec la raison documentée.
- Raison : le guide exige l'absence de régression face au modèle de référence ; sans elle, le cas de non-promotion de la phase 4 ne pourrait être que mis en scène.
- Alternative écartée : lire la production depuis les rapports JSON (pas de lien garanti avec le registre).
- Limite : le jeu de test est fixe ; si le marché change vraiment, il faudra le renouveler, sinon la gate protège l'ancien comportement.
- Preuve : src/gate/quality_gate.py, tests/test_gate_non_regression.py.

## 2026-12-10 : promotion du candidat A, réentraîné sur le feedback (C4, C5)
- Décision : candidat A promu en production (version 2).
- Constat : MAE de test 0,3490 contre 0,3521 pour la production (version 1), soit une variation de −0,0031 pour une tolérance de 0,02 ; R² de 0,789 ; gate ACCEPT.
- Raison : la règle de non-régression compare au modèle en production, pas seulement à des seuils fixes.
- Preuve : evidence/phase4/gate_decision_candidate_A_accept.json, captures 04 à 06.

## 2026-12-10 : non-promotion du candidat B (rejet de justesse)
- Décision : candidat B refusé ; il n'est pas enregistré et les alias n'ont pas bougé.
- Constat : MAE de test 0,3691 contre 0,3490 en production, soit +0,0201 pour une tolérance de 0,02 ; R² de 0,7814. Les seuils absolus sont respectés ; seule la règle `production_non_regression` échoue.
- Limite : le rejet tient à 0,0001. Il est réel et reproductible (graines fixes), mais marginal : un autre jeu de données ou une autre tolérance pourrait l'inverser.
- Preuve : evidence/phase4/gate_decision_candidate_B_reject.json, model_comparison_candidate_B.json, retrain_dataset_shift.json, captures 07 et 08. `make promote-staging` refuse (code 2) ; `make register-model` refuse aussi, avec une trace Python.

## 2026-12-10 : rollback de la version 2 vers la version 1
- Décision : retour arrière par `make rollback ROLLBACK_VERSION=1` (promotion staging, smoke test, promotion production, smoke test).
- Mesure : 5 min 55 s sous WSL (disque /mnt/c), avec l'image pré-construite : le build n'est pas compris. Elle comprend deux recréations du conteneur et trois smoke tests. Avant : version 2 en production ; après : version 1. La version 2 reste enregistrée (alias candidate).
- Limite : le rollback ne remonte que vers une version plus ancienne que la production (règle du registre).
- Preuve : evidence/phase4/09-rollback.png, evidence/phase4/rollback-v1.log.

## 2026-12-10 : cache de pip conservé d'un commit à l'autre dans le Dockerfile
- Décision : déplacer `ARG GIT_COMMIT`, `ARG MODEL_VERSION` et les `LABEL` après le `pip install`.
- Raison : un `ARG` déclaré avant un `RUN` en fait varier le cache ; chaque nouveau commit relançait l'installation complète de `pip` (environ 12 minutes sur le réseau disponible), y compris pendant la mesure du rollback et la validation de l'étudiante 1.
- Alternative écartée : ne pas toucher au Dockerfile et pré-construire l'image avant chaque démonstration.
- Preuve : commit b1a5454 (`Dockerfile`, 6 insertions et 6 suppressions).
- Vérification : un build avec un autre hash de commit (test123) termine en 22 secondes, les 12 étapes, dont `pip install`, étant servies par le cache (evidence/phase4/build-cache.log).

## 2026-12-11 : premier déploiement sur environnement vierge (défaut trouvé par la validation indépendante)
- Constat : sur un clone vierge au commit 2d562b5, `make gate` échoue avec « Registered model alias production not found », ce qui bloque la gate, l'enregistrement et les promotions.
- Cause : quand le modèle ou l'alias `production` n'existe pas, MLflow renvoie `INVALID_PARAMETER_VALUE` (et non `RESOURCE_DOES_NOT_EXIST`). `production_reference_mae` ne tolérait que le second code, donc la valeur `None` prévue pour le premier déploiement n'atteignait jamais la gate.
- Décision : `production_reference_mae` retourne `None` uniquement pour un alias ou un modèle absent. Toute autre erreur MLflow (service injoignable, tag `mae` manquant) continue de lever une exception. La gate trace la règle `production_non_regression` avec `passed: true`, `observed: null` et la raison « premier déploiement ».
- Alternative écartée : attraper toute `MlflowException`, ce qui désactiverait la règle en silence si MLflow est injoignable. Écartée aussi : contourner la règle par `--no-reference` dans le pipeline.
- Limite : les tests existants passaient `None` directement à la gate et ne couvraient pas l'appel à MLflow ; seule une machine sans alias `production` pouvait révéler le défaut.
- Preuve : commit 43c5235, `tests/test_production_reference.py` (3 tests, dont deux échouaient avant le correctif), suite complète : 62 tests passés.
