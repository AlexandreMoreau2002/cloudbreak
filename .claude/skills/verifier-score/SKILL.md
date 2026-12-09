---
name: verifier-score
description: Use when the Cloudbreak score must be checked against reality - the daily morning forecast capture, the Monday/Thursday verification pass, webcam labelling of sea-of-clouds cases, or any question on whether the score has reached the release gate (75 % detected, 85 % correct).
---

# Vérifier le score Cloudbreak

## Principe

Le protocole fait autorité : **lire `docs/fiabilite-meteo/suivi/protocole.md` en entier avant d'agir**, puis suivre ses étapes dans l'ordre. Ce skill ne fait que le lancer et en rappeler les pièges.

- **Capture du matin seule** (tâche quotidienne) : étape 1 du protocole, puis s'arrêter.
- **Passage complet** (lundi et jeudi) : étapes 1 à 7.

## Pièges qui faussent la mesure

| Tentation | Pourquoi c'est interdit |
|---|---|
| Jeter un œil au score avant d'étiqueter l'image | L'étiquette n'est plus aveugle : la mesure devient flatteuse |
| « Je rattraperai la capture demain » | Une prévision ne se recrée pas : J+1 et J+2 sont perdus pour ce jour |
| Lancer `--datasets test` « pour voir » | Le jeu de test s'use : il ne s'ouvre qu'à la recette 12.7, et chaque ouverture est tracée |
| Ajuster un seuil de `basins.json` parce que le calibrage est juste en dessous | Régler, c'est tricher pendant un passage ; ça se décide avec Alex, sur le jeu de réglage |
| Ranger les slugs dans `$PEAKS` | zsh ne découpe pas la variable : le script reçoit un seul slug et sort en `forecast_unknown_peak` |
| Supprimer une capture « en double » de `data/bench/forecast/` | Elle ne se recrée pas |
| Image floue ou de nuit étiquetée quand même | Utiliser `uncertain` |

## Fin de passage

- Compte rendu écrit, `cas.csv` et compte rendu committés sur `main` à la racine.
- **Ni push, ni PR, ni merge sans l'accord d'Alex.**
- Dans la réponse, donner les chiffres V1 sur le direct par horizon, les effectifs et la liste des étiquettes à revoir.
