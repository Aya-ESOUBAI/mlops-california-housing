# Handoff — Gate 1

## Statut

Phase 1 prête pour revue humaine. Aucun autre membre n'est déclaré avoir validé indépendamment les critères sans preuve de sa revue.

## Checklist technique

- [x] Cadrage métier complet
- [x] Dataset documenté
- [x] Empreinte SHA-256 vérifiable
- [x] Split 70/15/15 avec graine 42 documenté
- [x] Absence de fuite de données par séparation avant prétraitement
- [x] Contrôles de qualité valides et invalides disponibles
- [x] Trois modèles comparés dans MLflow
- [x] Modèle candidat identifié
- [x] Deux répétitions avec graine identique
- [x] Quality gate nominale ACCEPT
- [x] Quality gate dégradée REJECT
- [x] make pipeline disponible
- [x] README et documentation mis à jour

## Checklist humaine

À compléter par les responsables du projet :

- [x] Revue du cadrage métier
- [x] Validation des hypothèses de coûts (hypothèses documentées, non confirmées par un métier)
- [x] Validation du protocole split (70/15/15, graine 42, défini dans configs/params.yaml)
- [x] Validation des seuils (cohérents avec le guide et avec la gate)
- [ ] Signature Gate 1

## Reproduction

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
make pipeline
make test
```

## Preuves

- `data/raw/CHECKSUMS.txt`
- `reports/data_quality.json`
- `reports/model_comparison.json`
- `reports/gate_decision.json`
- `reports/gate_decision_reject.json`
- `evidence/phase1/`

## Métriques observées

Les valeurs exactes sont générées dans `reports/model_comparison.json`. Le candidat doit être identifié par MAE minimale sur la validation.
