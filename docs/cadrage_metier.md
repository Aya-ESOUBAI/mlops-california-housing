# Cadrage métier

## Contexte métier

Un agent immobilier doit proposer rapidement un prix de départ cohérent lorsqu'une propriété située en Californie est mise en vente. Les caractéristiques agrégées d'un quartier permettent d'estimer sa valeur médiane, mais ne remplacent ni une expertise locale ni une estimation officielle.

Ce projet vise à mettre en production un modèle traçable pour démontrer une chaîne MLOps reproductible. Son périmètre est limité à l'estimation automatique d'une valeur médiane de quartier.

## Problématique

Comment fournir à un agent immobilier une estimation reproductible du prix médian d'un quartier à partir de huit variables socio-économiques et géographiques ?

Comment garantir que le modèle reste assez précis, traçable, explicable et compatible avec le contexte historique des données ?

Comment éviter qu'une mesure trop optimiste ou trop pessimiste ne conduise à une décision commerciale défavorable ?

Comment prouver qu'un candidat est acceptable avant son enregistrement puis son éventuelle mise en production ?

Quel niveau de contrôle doit être appliqué compte tenu des limites du jeu de données California Housing de 1990 ?

## Bénéficiaire et décision prédictive

- **Bénéficiaire principal :** agent immobilier.
- **Décision concrète :** obtenir un intervalle de départ pour le prix médian d'un quartier avant une mise en vente.
- **Action associée :** l'agent confirme, ajuste ou exclut la proposition grâce à son expertise locale.
- **Valeur prédite :** médiane estimée des valeurs immobilières du quartier, exprimée en centaines de milliers de dollars.

La prédiction doit être présentée comme une aide à la décision. Elle ne constitue pas une évaluation officielle du logement ni une garantie de vente.

## Cible, horizon et contexte d'utilisation

La cible `MedHouseVal` représente la valeur médiane des logements d'un bloc de recensement, en unités de 100 000 dollars. Elle est dérivée du jeu de données California Housing issu du recensement de 1990.

Dans l'usage initial, le modèle fournit une estimation statique pour une consultation par agent immobilier. Aucun réentraînement automatique n'est prévu dans les phases 1 et 2. L'horizon d'utilisation doit rester court et doit faire l'objet d'une revue avant toute mise à jour du marché.

## Critères de succès

Les seuils suivants sont des hypothèses initiales à valider sur les données de ce projet. Ils ne sont pas des résultats observés.

| Critère | Seuil initial | Interprétation |
|---|---:|---|
| MAE | ≤ 0,45 | Erreur absolue moyenne maximale de 45 000 dollars |
| R² | ≥ 0,70 | Au moins 70 % de la variance expliquée sur le protocole d'évaluation |
| Non-régression | Dégradation MAE ≤ 0,02 | Mauvaise dégradation maximale face au modèle en production, lorsque disponible |
| Équité opérationnelle | Écart MAE entre sous-groupes ≤ 0,15 | Écart maximal de 15 000 dollars entre logements anciens et récents |
| Latence indicative | ≤ 200 ms | Objectif de réponse pour une prédiction individuelle hors chargement du modèle |

La MAE est la métrique principale parce qu'elle exprime directement une erreur moyenne facile à expliquer en dollars. Elle reste sensible aux erreurs importantes, mais évite le besoin d'une racine carrée pour interpréter le coût métier. Le R² est complémentaire : il indique dans quelle mesure le modèle explique la dispersion globale sans exprimer une unité monétaire.

## Coûts métier et hypothèses

Deux coûts doivent être distingués :

- Une sous-estimation peut entraîner un prix de départ trop bas, une perte de marge potentielle, des négociations défavorables ou un temps de vente plus long.
- Une surestimation peut décourager les acheteurs, réduire les visites ou obliger à baisser le prix après publication.

Les hypothèses monétaires suivantes sont un cadrage initial et doivent être confirmées par le métier :

| Hypothèse | Valeur | Justification |
|---|---:|---|
| MAE maximale acceptable | 45 000 dollars | Alignée sur le seuil initial MAE ≤ 0,45 |
| Coût indicatif d'une sous-estimation | 5 % de la valeur estimée | Hypothèse métier à confirmer |
| Coût indicatif d'une surestimation | 3 % de la valeur estimée | Hypothèse métier à confirmer |
| Coût maximum d'échec de disponibilité | 1 heure d'attente agent | Hypothèse à remplacer par une mesure réelle |

Ces valeurs ne sont pas des mesures observées et ne doivent pas être utilisées comme preuves de performance sans validation humaine.

## Contraintes

- **Latence :** une prédiction doit être disponible rapidement en usage interactif ; l'objectif initial est inférieur à 200 ms hors démarrage du service.
- **Explicabilité :** les variables d'entrée, les unités, les erreurs de modèle et les limites doivent être documentées. Les modèles linéaires servent de référence explicable ; les modèles ensemblistes peuvent améliorer la performance au prix d'une interprétation moins directe.
- **Confidentialité :** les données du projet sont agrégées et publiques. Aucun identifiant personnel ou adresse précise ne doit être ajouté.
- **Anonymisation :** le jeu fourni ne contient pas de données individuelles directement identifiantes ; toute source ultérieure doit être minimisée et anonymisée avant utilisation.

## Modèles simples et proportionnés

Une régression linéaire constitue la baseline interprétable. Random Forest et Gradient Boosting offrent des compromis plus complexes sur les relations non linéaires. Ces trois familles sont proportionnées à un problème tabulaire de taille modérée, aux capacités disponibles et aux exigences de reproductibilité du projet. Un modèle plus complexe n'est pas retenu par défaut sans gain mesurable sur la validation.

## Risques

| Risque | Mesure de maîtrise |
|---|---|
| Biais géographique | Suivi des sous-groupes pertinents et limitation explicite de l'usage hors contexte californien |
| Fuite de données | Split défini avant le prétraitement, pipelines Scikit-learn ajustés sur le train uniquement |
| Dérive des données | Comparaison de distributions, suivi futur des entrées et réévaluation sur données plus récentes |
| Surapprentissage | Sélection sur validation et évaluation finale réservée au test |
| Erreur d'attribution | Conservation du hash des données, du hash Git identifié, des paramètres et du run MLflow |
| Mauvaise interprétation | Libellés explicites indiquant une estimation agrégée, pas une estimation individuelle |

## Limites du dataset

- Les observations proviennent du recensement californien de 1990.
- La cible est plafonnée autour de 500 000 dollars.
- Certaines variables présentent des valeurs extrêmes ou des distributions fortement asymétriques.
- Les données peuvent comporter des biais géographiques et historiques.
- Le jeu ne garantit pas la généralisation au marché immobilier actuel.
- Une prédiction estime la valeur médiane d'un quartier ou d'un bloc agrégé, et non le prix exact d'un logement individuel.