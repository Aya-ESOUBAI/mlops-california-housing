# Handoff — Gate 1

## Statut

La revue indépendante de Gate 1 par Oumaima EL ANSARI a été réalisée le 05/12/2026 et documentée dans la PR #3 (`feat/etu2-validation-gate2`). Les critères de revue ci-dessous sont attestés; les hypothèses de coûts sont documentées, mais ne sont pas confirmées par un métier. La signature de la responsable est renseignée ci-dessous.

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

Revue indépendante consignée dans la PR #3 :

- [x] Revue du cadrage métier
- [x] Hypothèses de coûts documentées (non confirmées par un métier)
- [x] Protocole split vérifié (70/15/15, graine 42, défini dans `configs/params.yaml`)
- [x] Seuils vérifiés (cohérents avec le guide et avec la gate)
- [x] Signature Gate 1 — Aya ESOUBAI, 05/12/2026, commit `3529ed4`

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

## Signature de la responsable

| Champ | Valeur |
|---|---|
| Nom | Aya ESOUBAI |
| Date | 05/12/2026 |
| Rôle | responsable des phases 1 et 2 |
| Commit Gate 1 | `3529ed4ff62eef41d631a6156076e7d1ea4a3468` |
| Signature | Aya ESOUBAI — 05/12/2026 — commit 3529ed4 |

Le commit `3529ed4ff62eef41d631a6156076e7d1ea4a3468` correspond au commit visé par le tag `gate-1-ok`.

## Signature du validateur indépendant

| Champ | Valeur |
|---|---|
| Nom | Oumaima EL ANSARI |
| Date de validation | 05/12/2026 |
| Date de signature | 06/12/2026 |
| Rôle | validatrice indépendante, étudiante 2 (phases 3 et 4) |
| Commit validé | `07757e2862d831f209079369890b8783dac966ee` (tag `gate-2-ok`) |
| Signature | Oumaima EL ANSARI — 06/12/2026 — commit 07757e2 |

Validation réalisée sur un clone vierge au tag `gate-2-ok` (WSL Ubuntu, Docker 29.2.0) : `make pipeline` (qualité PASS, gate ACCEPT), `make test` (22 tests), `make serve`, tests API, promotion en production. Les contenus de la Gate 1 (pipeline, qualité des données, quality gate ACCEPT et REJECT) ont été vérifiés à ce commit, qui inclut le commit `3529ed4` du tag `gate-1-ok`. Observations et preuves : `docs/handoff/gate-2.md` et `evidence/phase3/`.
