# Matrice des preuves

| Exigence | Fichier / Commande / Capture | Résultat attendu | Statut |
|---|---|---|---|
| Cadrage métier | docs/cadrage_metier.md | Contexte, bénéfice, cible, seuils, coûts, contraintes, risques et limites documentés | Réalisé — preuve documentaire |
| Traçabilité des données | data/raw/CHECKSUMS.txt | SHA-256 vérifié | Réalisé — preuve générée |
| Dictionnaire de données | data/DATA_DICTIONARY.md | Colonnes documentées | Réalisé — preuve documentaire |
| Validation des données | reports/data_quality.json | Scénarios valide OK et corrompu KO, preuves séparées | Réalisé — tests et rapports réels |
| Reproductibilité | make pipeline | Pipeline complet fonctionnel, ingestion→gate | Réalisé — evidence/phase1/pipeline.log |
| Suivi des expériences | MLflow | Trois modèles comparés sur validation, avec répétitions reproductibles | Réalisé — runs SQLite/artefacts réels |
| Quality Gate | reports/gate_decision.json | Scénarios ACCEPT réel et REJECT dégradé séparés | Réalisé — preuves JSON réelles |
| Registre du modèle | MLflow Registry | Version ACCEPT avec artefacts accessibles; alias candidate, staging et production sur la version 4 | Réalisé — alias v4 et artefacts v3/v4 vérifiés depuis le conteneur; `evidence/phase2/docker/runtime-validation-final-20261203.log` |
| API REST | docs/contrat_api.md | Endpoints fonctionnels et version exacte traçable | Réalisé — quatre endpoints HTTP 200, versions 3 durant rollback et 4 après restauration; preuves dans `evidence/phase2/deployment/rollback-tagged-runtime-20261203.log` et `production-image-tag-verified-20261203.log` |
| Tests automatisés | pytest | Suite étendue passante, isolée du registre local préinitialisé | Réalisé — 22 passed, 57 %; checkout d'essai isolé dans `ci/clean-runner-20261203.log` |
| Packaging | Dockerfile / Compose | Images requises construites, services healthy, accès MLflow et smoke API | Réalisé dans WSL Ubuntu, contexte Docker `default`, Engine 29.1.3, Compose 2.40.3; images API v3/v4, services healthy et quatre routes HTTP 200. C: final: 9,1 Go libres. Logs sous `evidence/phase2/docker/` |
| CI/CD | GitHub Actions | Checkout propre, lint, pipeline, quality gate nominal/dégradée, tests, couverture et build Docker | Validations CI locales propres déjà archivées; reprise locale lint PASS, 22 tests PASS (57%), compile PASS. Runs GitHub vert/rouge à déclencher après commit/push |
| Déploiement | docs/strategie_deploiement.md | Alias ACCEPT, staging, production, version active et rollback vérifié | Réalisé avec tags: v4→v3 ACCEPT, smoke staging/production v3, restauration staging/production v4. Tous les alias finaux v4; l'image déployée et son label sont v4. Preuves sous `evidence/phase2/deployment/` |
| Validation reprise | evidence/phase2/resume/ | Lint, tests, compilation et diagnostic service | Réalisé localement après correction Makefile: lint PASS, 22 tests PASS (57%), compile PASS; `validation-post-make-fix-20261203.log` |
| Gate 2 handoff | docs/handoff/gate-2.md | Checklist, limites, prochaines actions et noms/commandes des captures | Handoff et captures locales documentés; runs GitHub, captures manuelles et signatures restent à faire |
| Gate 1 handoff | docs/handoff/gate-1.md | Checklist technique et humaine, reproduction et preuves | Réalisé — preuve documentaire |