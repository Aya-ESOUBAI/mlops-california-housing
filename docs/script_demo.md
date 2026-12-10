# Script de démonstration (4 minutes)

## Avant de commencer (hors chronomètre)
- Relancer la stack : `docker compose up -d --wait`
- Vérifier : `curl -s http://127.0.0.1:8000/model-info` affiche la version 1, alias production
- Ouvrir : `evidence/phase4/09-rollback.png` et `evidence/phase4/rollback-v1.log`
- Plan B : vidéo du rollback avec chronomètre visible

## 0:00 – 0:30 · Pourquoi on ré-entraîne
- Marché stable : MAE 0,3077, R² 0,8329, pas d'alerte (code 0)
- Marché +30 % : MAE 0,7119 (seuil 0,45), R² 0,5795 (seuil 0,70), alerte (code 1)
- Le ré-entraînement sur les retours terrain produit le candidat B

## 0:30 – 1:30 · Non-promotion, en direct
- Commande : `make demo-reject`
- À montrer : décision REJECT, règle `production_non_regression` (0,0201 pour une tolérance de 0,02), message « Promotion refused: quality gate decision is not ACCEPT », code de sortie 2
- À dire : les alias ne bougent pas, la production reste sur la version en place
- À dire aussi : le refus est réel mais marginal (0,0001 au-dessus du seuil)

## 1:30 – 3:00 · Rollback, à partir des preuves
- `rollback-v1.log` et capture `09` : version 2 vers version 1, smoke test en staging puis en production
- Annoncer la durée mesurée : 5 min 55 s sous WSL (image déjà construite), trop long pour le direct
- En direct : `curl -s http://127.0.0.1:8000/model-info` affiche la version 1, alias production

## 3:00 – 4:00 · Limites et questions
- Retours simulés à partir des jeux de validation et de test
- Jeu de test fixe : à renouveler si le marché change vraiment
- Rejet de B à 0,0001 : reproductible (graines fixes) mais marginal

## Plan B
- Vidéo chronométrée du rollback
- Si la stack ne démarre pas : captures `07` (rejet de B) et `08` (promotion refusée)
