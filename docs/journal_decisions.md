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