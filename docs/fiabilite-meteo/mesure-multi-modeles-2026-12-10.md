# Seuils, modèles fins et formule multi-modèles — mesure du 2026-12-10

Banc de vérité, score V1 de `develop` (backend 56740fe), jeux **réglage** (2026-10-01 → 2026-12-07, 851 créneaux tranchés, 148 mers) et **validation** (2025-11-01 → 2025-12-31, 743 créneaux, 118 mers). Le jeu de test n'a pas été ouvert. Objectif : 75 % des mers détectées, 85 % d'annonces justes.

Scripts de mesure hors repo (bac à sable de session) ; captures Open-Meteo dans `backend/data/bench/captures/` (non versionné) : `icon_d2` et `meteofrance_arome_france`, 5 sommets, deux saisons.

## 1. Seuils moins stricts

24 combinaisons : nuages bas bloquants 45/35/25 %, nuages bas minimum pour « high » 55/45/35 %, humidité de couche 88/82 %, annonce dès « high » ou dès « medium ».

| | Réglage | Validation |
|---|---|---|
| V1 actuel | 34 % / 85 % | 44 % / 75 % |
| Meilleur réglage trouvé | 36 % / 79 % | 48 % / 70 % |

Gain de 1 à 2 points au plus. Sur les mers ratées, le modèle voit des nuages bas en vallée dans 80 cas sur 98 (réglage) et 44 sur 66 (validation). Ce qui bloque : sommet jugé dans le nuage, pas de couche saturée, pas d'inversion. Le seuil des 45 % n'est pas le verrou.

## 2. Modèles plus fins (même API Open-Meteo)

| Modèle | Réglage | Validation |
|---|---|---|
| best_match (actuel) | 34 % / 85 % | 44 % / 75 % |
| ICON-D2 (2 km) | 32 % / 84 % | 41 % / 76 % |
| AROME France (2,5 km), sans 975 hPa | 27 % / 71 % | 23 % / 75 % |
| Actuel **ou** AROME | 45 % / 74 % | 52 % / 72 % |

- `best_match` s'appuie déjà sur ICON-D2 sur ces sommets : aucun apport.
- AROME HD (1,3 km) ne fournit aucun niveau de pression dans l'API historique : inutilisable.
- ICON-CH2 ne fournit que les variables de surface (pas de profil vertical).

## 3. Formule apprise sur tous les modèles

Régression logistique (L2, validation croisée par jour), apprise sur une saison et testée sur l'autre, dans les deux sens. Variables par modèle : nuages bas sommet et vallée, couverture totale au sommet, vent, humidité, écart de température sommet/vallée, et sorties V1 (score, haut de couche, émergence, brouillard, inversion). Puis ajout de combinaisons « nuages en bas et ciel clair au sommet » et de l'accord entre modèles.

| Variante | Testée sur validation (seuil 0,5) | Pour 85 % justes |
|---|---|---|
| Modèle actuel seul | 50 % / 73 % | non atteint |
| Actuel + AROME | 48 % / 76 % | 34 % détectées |
| Les quatre modèles | 47 % / 74 % | 38 % détectées |
| Quatre modèles + combinaisons | 49 % / 72 % | 11 à 35 % détectées |

Pour détecter 75 % des mers, la justesse retombe vers 55 %.

## Conclusion

Toutes les pistes butent sur la même frontière : environ **50 % des mers détectées pour 75 % d'annonces justes**. Ni les seuils, ni les modèles plus fins, ni une formule qui combine tout ne la franchissent. L'information manquante n'est pas dans les prévisions disponibles : les nappes fines de vallée y sont mal représentées, quel que soit le modèle.

Pistes restantes, à décider : redéfinir l'objectif de la release, ajouter une observation le jour même (`observation-j0-sources.md`), ou contrôler la qualité de la vérité du banc elle-même.

## 4. Observation de la veille et du matin (2026-12-14)

Mesure sur les seules étiquettes du banc, sans téléchargement.

| Règle | Réglage | Validation |
|---|---|---|
| Mer la veille → annonce le lendemain (J+1) | 53 % / 40 % | 57 % / 41 % |
| Mer l'avant-veille → annonce (J+2) | 36 % / 29 % | 44 % / 34 % |
| Mer à 9 h → annonce pour 12 h et 15 h (J0) | 71 % / 73 % | 83 % / 67 % |
| Quatre modèles + mer la veille (formule apprise, seuil 0,5) | 43 % / 71 % | 50 % / 76 % |

La persistance n'aide pas à J+1 ni à J+2. L'observation du matin aide pour le jour même seulement. Réserve : ces étiquettes viennent des mêmes sources que la vérité du banc, ce qui avantage la règle J0.
