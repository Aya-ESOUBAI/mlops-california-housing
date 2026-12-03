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
| Registre du modèle | MLflow Registry | Versions et alias | À faire |
| API REST | docs/contrat_api.md | Endpoints fonctionnels | À faire |
| Tests automatisés | pytest | 7 tests passants | Réalisé — evidence/phase1/tests.log |
| Packaging | Dockerfile | Image reproductible | À faire |
| CI/CD | GitHub Actions | Run vert et rouge | À faire |
| Déploiement | docs/strategie_deploiement.md | Stratégie documentée | À faire |
| Gate 1 handoff | docs/handoff/gate-1.md | Checklist technique et humaine, reproduction et preuves | Réalisé — preuve documentaire |