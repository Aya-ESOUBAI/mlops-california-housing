# Dictionnaire des données

## Source

Les données sont téléchargées automatiquement depuis Scikit-learn avec `fetch_california_housing(as_frame=True)`. Elles proviennent du recensement californien de 1990. Les conditions de réutilisation sont vérifiées dans la documentation du jeu distribué par Scikit-learn.

Le fichier brut est conservé dans `data/raw/california_housing.csv`. Son intégrité est vérifiée avec SHA-256 dans `data/raw/CHECKSUMS.txt`.

## Colonnes

| Colonne | Type | Signification | Unité | Valeurs autorisées | Rôle |
|---|---|---|---|---|---|
| MedInc | Float numérique | Revenu médian des ménages du bloc | dizaines de milliers de dollars | > 0 | Feature |
| HouseAge | Float numérique | Âge médian des logements du bloc | années | ≥ 0 | Feature |
| AveRooms | Float numérique | Nombre moyen de pièces par ménage | pièces/ménage | > 0 | Feature |
| AveBedrms | Float numérique | Nombre moyen de chambres par ménage | chambres/ménage | > 0 | Feature |
| Population | Float numérique | Population du bloc | personnes | ≥ 0 | Feature |
| AveOccup | Float numérique | Nombre moyen d'occupants par ménage | occupants/ménage | > 0 | Feature |
| Latitude | Float numérique | Latitude du bloc | degrés décimaux | -90 à 90 | Feature |
| Longitude | Float numérique | Longitude du bloc | degrés décimaux | -180 à 180 | Feature |
| MedHouseVal | Float numérique | Valeur médiane des logements du bloc | centaines de milliers de dollars | > 0 ; plafond proche de 5 | Cible |

## Limites

- Les données datent de 1990 et ne représentent pas le marché immobilier actuel.
- `MedHouseVal` est plafonnée autour de 5,0 (500 000 dollars).
- Les blocs peuvent présenter des valeurs extrêmes et des biais géographiques.
- Le jeu décrit une médiane agrégée de quartier, pas le prix d'une propriété individuelle.