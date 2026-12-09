# Epic 12a — Banc de vérité et protocole de vérification

Premier morceau de l'Epic 12 « Score fiable » (stories 12.0 et 12.5). Spec :
`docs/superpowers/specs/2026-12-08-epic-12a-score-fiable-design.md`. Étude d'origine :
`docs/fiabilite-meteo/etude-epic-12/synthese.md`.

## L'idée en une image

L'app est comme un élève qui prédit la météo. Jusqu'ici, on corrigeait sa copie avec **une seule
webcam** et une poignée de jours : impossible de savoir s'il progresse vraiment.

Ce morceau construit **le professeur** : un banc qui sait, jour par jour et heure par heure, s'il y
avait vraiment une mer de nuages sous cinq sommets, puis qui compte combien de fois l'app l'a vue,
ratée ou inventée. Et un **rendez-vous fixe** (lundi et jeudi) pour relire les copies.

Rien ne change dans l'app ni dans le score de production. On ne fait que mesurer.

## Comment on sait qu'il y avait une mer de nuages

Trois témoins par bassin :

```
        sommet (ex. Moucherotte 1 901 m)
           ▲
           │   station d'altitude (Météo-France / MeteoSwiss)
           │   « est-ce que je suis sec, ou dans le nuage ? »
  ~~~~~~~~~│~~~~~~~~~~~~~~~~~~~~~~~~~~~~  ← mer de nuages ?
           │
   aéroport de vallée (METAR)
   « je vois un plafond BKN/OVC à 1 000 m »
           +  webcam au sommet (quand elle existe) : la photo tranche tout
```

Règle automatique, pour un créneau (bassin, jour, heure) :

| Ce que disent les témoins | Classement |
|---|---|
| plafond BKN/OVC/VV sous le sommet − 100 m (et sous la station − 50 m) **et** station sèche (humidité ≤ 85 %) | **mer sûre** |
| aucun nuage sous le sommet (ciel clair, CAVOK, FEW seul) **ou** station dans le nuage (humidité ≥ 97 %) | **pas de mer sûre** |
| tout le reste, ou une donnée manquante | **douteux** (compté à part, jamais deviné) |

La webcam prime toujours. Les seuils 85 / 97 % sont **réglés contre la webcam** (`truth-check`) :
la règle n'est acceptée que si elle est d'accord au moins 9 fois sur 10 avec la photo, en
tranchant au moins la moitié des cas.

## Les cinq bassins de départ

| Bassin | Sommet | Aéroport | Station d'altitude |
|---|---|---|---|
| Grenoble | Moucherotte | LFLS | Météo-France 38567002 |
| Chambéry | Belvédère du Revard | LFLB | Météo-France 73051001 |
| Annecy | Crêt de Châtillon | LFLP | Météo-France 73051001 |
| Genève | La Dôle | LSGG | MeteoSwiss DOL |
| Clermont-Ferrand | Puy de Dôme | LFLC | Météo-France 63098001 |

Configuration : `backend/scripts/replay/basins.json`. Le premier passage inventorie d'autres bassins
(Grand Colombier, Grand Ballon, Mont Ventoux, Pic du Midi).

## Pas de triche : quatre jeux de dates

```
 2025-11 ─ 2025-12        2026-01 ─ 2026-03        2026-10 ─ 2026-12-07     2026-12-08 →
 ┌──────────────┐         ┌──────────────┐         ┌──────────────┐        ┌──────────┐
 │  validation  │         │     TEST     │         │   réglage    │        │  direct  │
 │ choisir entre│         │ verrouillé : │         │ essais libres│        │ protocole│
 │  variantes   │         │ --final, une │         │              │        │ lundi/jeu│
 └──────────────┘         │ fois/version,│         └──────────────┘        └──────────┘
                          │ tracé en CSV │
                          └──────────────┘
```

Le jeu de test sert à donner la note finale d'une version. Chaque ouverture est inscrite dans
`docs/fiabilite-meteo/suivi/usage-jeu-test.csv` : on voit combien de fois on l'a regardé.

## Le flux complet

```
 fetch_truth.py ──► data/bench/truth/            (METAR, stations : réseau, une fois)
                         │
 capture_open_meteo.py ──► data/bench/captures/  (prévisions passées, tranches de 31 j, 70 s)
 capture_forecast.py ───► data/bench/forecast/   (vraie prévision J0→J+2, chaque passage)
                         │
                         ▼
 replay_score.py truth
   ├─ vérité par créneau (truth.py + basins.py, webcam d'abord)
   ├─ rejeu V0 / V1 / repère sur les captures (engine.py, horizon J+0/J+1/J+2)
   ├─ jointure (truth_metrics.py)
   └─ rapport : mers détectées / mers sûres, annonces justes / annonces,
                par horizon, par bassin, par jeu, + la « porte » qui a bloqué
                chaque mer ratée (gates.py)
```

La **porte**, c'est l'endroit de la chaîne V1 qui a dit non : vallée trop claire, aucune couche
saturée, couche non bornée, haut de couche au-dessus du sommet, plafond d'inversion, vent, sommet
dans le nuage, ou score brut trop bas. C'est elle qui dit quoi corriger ensuite (plan 2 :
stories 12.1 à 12.4).

Seuil de MEP pour tout l'Epic 12 : au moins **75 % des mers détectées** et **85 % d'annonces
justes** (une annonce = verdict `high`).

## Le rendez-vous du lundi et du jeudi (story 12.5)

`docs/fiabilite-meteo/protocole-verification.md`, appliqué par le skill local
`.claude/skills/verif-mer-de-nuages/` :

1. webcams **d'abord, à l'aveugle** (étiquette avant de regarder un score) ;
2. vérité automatique de la période ;
3. capture de la prévision du jour (J0 à J+2) ;
4. comparaison production / candidate, mers ratées et fausses alertes avec leur porte ;
5. une piste d'amélioration, testée seulement sur le réglage ou le direct ;
6. compte rendu `docs/fiabilite-meteo/suivi/AAAA-MM-JJ.md`, cas ajoutés à `suivi/cas.csv`,
   trois lignes à Alex ; commit local, jamais de push sans accord.

Alex revoit environ une étiquette webcam sur dix. La planification automatique (lundi et jeudi)
n'est créée qu'après son accord.

## Fichiers impactés

| Fichier | Rôle |
|---|---|
| `backend/scripts/replay/truth_sources.py` | lit METAR, stations, étiquettes webcam |
| `backend/scripts/replay/truth.py` | règle à trois classes, calibrage contre la webcam |
| `backend/scripts/replay/basins.json`, `basins.py` | bassins, seuils, lecture des observations |
| `backend/scripts/fetch_truth.py` | téléchargement des observations |
| `backend/scripts/capture_open_meteo.py` | + 875 hPa, tranches de 31 jours, reprise, plusieurs sommets |
| `backend/scripts/capture_forecast.py` | prévision du jour J0 à J+2 |
| `backend/scripts/replay/gates.py`, `engine.py` | porte V1, horizon de prévision |
| `backend/scripts/replay/datasets.py` | jeux de dates, verrou du test |
| `backend/scripts/replay/truth_metrics.py` | métriques et rapport |
| `backend/scripts/replay_score.py` | sous-commandes `truth` et `truth-check` |
| `backend/docs/story-12-0-banc-verite.md` | doc de la story et premiers chiffres |
| `docs/fiabilite-meteo/suivi/` | étiquettes, journal du jeu de test, comptes rendus |
| `docs/fiabilite-meteo/protocole-verification.md` | protocole |

Aucun fichier de `backend/app/` ni du mobile n'est modifié.
