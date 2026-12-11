# Gate 4 : fiche de passage de relais (Phase 4, Cycle de vie)

## État du projet
- `POST /feedback` : enregistre la valeur réelle d'un `prediction_id` dans `logs/feedback.jsonl` (contrat dans `docs/contrat_api.md`)
- Performance réelle : `src/monitoring/performance.py` (MAE, RMSE, R² par version de modèle ; seuils MAE ≤ 0,45, R² ≥ 0,70, au moins 30 paires)
- Retours simulés : `src/monitoring/simulate_feedback.py` (modes stable et market-shift)
- Ré-entraînement sur les retours : `src/monitoring/retrain_data.py`
- Quality gate avec règle de non-régression par rapport à la production (dégradation maximale 0,02)
- Cycle de promotion : `make register-model`, `make promote-staging`, `make promote-production`, `make rollback ROLLBACK_VERSION=1`
- Démo : `make demo-reject` (`scripts/demo_reject.sh`) et `docs/script_demo.md`

## Prérequis (machine propre)

Suivre `docs/handoff/gate-3.md` jusqu'à l'alias production sur la version 1, puis :

```bash
MLFLOW_MODEL_ALIAS=production make serve
```

## Commandes de validation (machine propre)

### 1. Performance réelle

```bash
# Marché stable (code de sortie 0 attendu)
.venv/bin/python -m src.monitoring.simulate_feedback --mode stable --n 200
.venv/bin/python -m src.monitoring.performance --last 200; echo $?

# Marché +30 % (code de sortie 1 attendu)
.venv/bin/python -m src.monitoring.simulate_feedback --mode market-shift --n 200
.venv/bin/python -m src.monitoring.performance --last 200; echo $?
```

### 2. Candidat A (retours stables) : ré-entraînement, gate ACCEPT, promotion

Ne rien commiter entre l'entraînement et la promotion : la promotion vérifie que le commit de la gate est le commit courant.

```bash
.venv/bin/python -m src.monitoring.simulate_feedback --mode stable --n 1500 --data data/processed/validation.csv
.venv/bin/python -m src.monitoring.retrain_data --last 1500
.venv/bin/python src/training/train.py --train-data data/retrain/train.csv --validation-data data/retrain/validation.csv
make gate
make register-model
MLFLOW_MODEL_ALIAS=staging make serve
make promote-production
```

### 3. Candidat B (retours +30 %) : non-promotion

Les retours viennent du jeu de validation (jamais du jeu de test). Lancer ces trois commandes à la suite, sans autre simulation entre elles : `retrain_data --last 2400` lit les 2400 dernières lignes de `logs/feedback.jsonl`. L'API doit servir l'alias production.

```bash
.venv/bin/python -m src.monitoring.simulate_feedback --mode market-shift --n 2400 --data data/processed/validation.csv
.venv/bin/python -m src.monitoring.retrain_data --last 2400 --output-dir data/retrain_shift --summary reports/retrain_dataset_shift.json
.venv/bin/python src/training/train.py --train-data data/retrain_shift/train.csv --validation-data data/retrain_shift/validation.csv
```

Attendu : `train=16848 validation=696`, puis MAE de test 0,3691.

```bash
make gate               # REJECT attendu
make register-model     # refusé (affiche une trace Python)
make promote-staging    # refusé, code de sortie 2, les alias ne bougent pas
```

Pour la démo, `make demo-reject` rejoue le refus à partir du rapport REJECT enregistré dans `evidence/phase4/`, puis restaure les rapports suivis par git.

### 4. Rollback

```bash
make rollback ROLLBACK_VERSION=1
curl -s http://127.0.0.1:8000/model-info
```

Durée mesurée : 5 min 55 s sous WSL (image déjà construite).

## Résultats obtenus

| Cas | MAE de test | R² | Référence (production) | Décision |
|---|---|---|---|---|
| Candidat A (retours stables) | 0,3490 | 0,789 | 0,3521 | ACCEPT, promu en version 2 |
| Candidat B (retours +30 %) | 0,3691 | 0,781 | 0,3490 | REJECT (+0,0201 pour une tolérance de 0,02) |

- Performance réelle, marché stable : MAE 0,3077, R² 0,8329, aucune alerte (code 0)
- Performance réelle, marché +30 % : MAE 0,7119, R² 0,5795, alerte (code 1)
- Répétitions d'entraînement identiques (reproductibilité vérifiée pour les trois algorithmes)
- Rollback de la version 2 vers la version 1 : 5 min 55 s ; `/model-info` indique la version 1, alias production
- Preuves : `evidence/phase4/` (captures 01 à 09, rapports JSON, `rollback-v1.log`)

## Limites connues
- Les retours sont simulés à partir des jeux de validation et de test, pas de ventes réelles
- Le rejet du candidat B tient à 0,0001 : réel et reproductible (graines fixes), mais marginal
- Le jeu de test est fixe : si le marché change vraiment, il devra être renouvelé
- Les rapports de comparaison portent `git_dirty: true` (arbre de travail non propre lors de l'entraînement)
- `make register-model` affiche une trace Python quand la gate rejette (le refus est bien appliqué)
- Le rollback prend près de 6 minutes sous WSL (dépôt sous `/mnt/c`)
- Le résultat du candidat B dépend de la fenêtre de ré-entraînement (les 2400 derniers retours du journal) : pendant la validation indépendante, 41 retours supplémentaires ont donné une MAE de test de 0,3690 et une décision ACCEPT (observations 7 à 9). Le rejet n'est pas robuste à de petites variations de la fenêtre ; ne lancer aucune autre simulation entre les trois commandes.
- `/model-info` retourne `registered_date` et `training_date` à null (déjà relevé à la Gate 2), limite non bloquante

## Critères de sortie
- [x] `POST /feedback` et performance réelle (captures 01 à 03)
- [x] Promotion du candidat A, gate ACCEPT (captures 04 à 06)
- [x] Non-promotion du candidat B, gate REJECT (captures 07 et 08)
- [x] Rollback vérifié (capture 09, `rollback-v1.log`)
- [x] Journal de décisions et matrice de preuves à jour
- [x] Validation indépendante sur machine propre (Aya ESOUBAI, 11/12/2026, commit 64d5386)
- [ ] PR mergée, tags gate-4-ok et v1.0-soutenance

## Observations de la validation indépendante

1. Sur un clone vierge au commit 2d562b5, `make gate` échouait avec « Registered model alias production not found » (`production_reference_mae`, `src/registry/model_registry.py`). Défaut trouvé par Aya ESOUBAI : mes validations précédentes se faisaient sur une machine où l'alias `production` existait déjà.
2. Corrigé au commit 43c5235 : la fonction retourne `None` uniquement quand l'alias ou le modèle est absent, les autres erreurs MLflow restent levées, et la gate trace la règle « premier déploiement » dans son rapport. Trois tests (`tests/test_production_reference.py`) et suite complète : 62 tests passés.
3. La validation reprend au commit corrigé ; les signatures ci-dessous portent le commit validé.

4. Validation indépendante réalisée par Aya ESOUBAI le 11/12/2026 sur un nouveau clone au commit `64d5386`. La pipeline initiale fonctionne correctement en l'absence de l'alias production.
5. Performance réelle reproduite : marché stable (MAE = 0,3077, R² = 0,8329, code 0) et market-shift (MAE = 0,7119, R² = 0,5795, code 1).
6. Candidat A : MAE de test = 0,3490435578, R² = 0,7890229684. Gate ACCEPT, enregistrement et promotion en version 2 confirmés.
7. Incident de validation : une deuxième simulation du candidat B, interrompue manuellement, a ajouté 41 feedbacks supplémentaires. Cette modification de la fenêtre de ré-entraînement a produit une MAE de 0,3689758376, une décision ACCEPT et un enregistrement en version 3.
8. Reprise contrôlée : reconstruction de la fenêtre initiale à partir des 4300 premières lignes du journal, puis sélection des 2400 derniers feedbacks de cette copie via le paramètre `--feedback`. Le journal original, le code source et les seuils sont restés inchangés.
9. Candidat B corrigé : train = 16848, validation = 696, MAE de test = 0,3691477917, R² = 0,7813966005. Dégradation de 0,0201042339 par rapport à la production, supérieure au seuil de 0,02. Gate REJECT et refus d'enregistrement confirmés. Le refus de promotion staging a également été confirmé après le rollback (code 2).
10. Rollback de la version 2 vers la version 1 confirmé. Les quatre endpoints retournent HTTP 200 après restauration. Les conteneurs API et MLflow sont Healthy. La durée exacte du rollback indépendant n'a pas été relevée dans les preuves communiquées.
11. État final du registre : candidate = 3, staging = 1, production = 1. La version 3 résiduelle a été conservée pour assurer la traçabilité de l'incident et n'a jamais été déployée en production. Aucune version 4 n'a été créée.
12. Limite non bloquante : les champs `registered_date` et `training_date` retournés par `/model-info` sont à null.
13. Conclusion : les résultats fonctionnels attendus sont reproduits. La validation du candidat B a nécessité une reprise contrôlée, documentée ci-dessus.

## Signatures
- Étudiant 2 : Oumaima EL ANSARI, 11/12/2026, commit 64d5386
- Étudiant 1 : Aya ESOUBAI, 11/12/2026, commit 64d5386
