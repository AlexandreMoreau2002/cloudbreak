# Plan — fiabiliser la détection de mer de nuages (Epic 11)

**Priorité n°1 depuis le 2026-12-07.** Statut : **plan figé**, décisions D1 à D7 tranchées par Alex le 2026-12-07, aucun code écrit. Alex lance lui-même le développement. On coche et on retire au fil de l'eau. Preuves et données : [audit du Moucherotte](audit-moucherotte-2026-12-06.md) et [contre-enquête Vercors et Bauges](contre-enquete-deux-bassins-2026-12-06.md). Fonctionnement du score, formules et historique par version : [`docs/contexte/score-fonctionnement.md`](../contexte/score-fonctionnement.md), **créée par la story 11.0** (lien actif, V0 documentée), puis **mise à jour dans chaque story qui touche la formule, ses entrées ou ses sorties** (11.1, 11.3 et surtout 11.4).

## Constat

- **Cas de recette** : 6/12/2026 à 12 h, Moucherotte (1 901 m) au-dessus de Grenoble (215 m). La prod 1.2.0 affiche « Pas de nuages » (score 0, verdict `none`) alors que la vallée est sous une mer de nuages. Le prototype V1 donne `high` 95, couche à 708-925 m, sommet qui émerge d'environ 1 000 m.
- **Sur 30 jours** (Moucherotte et Revard, 43 midis comparés aux webcams) : les 8 mers continues obtiennent 0/100 au rejeu, les 11 vues où le sommet est dans le nuage obtiennent 31 à 37/100. Le classement est inversé.
- **Simulation 14 jours** (26/11-09/12) : V0 jamais `medium`/`high` ; V1 `high` les 6, 7, 8/12 et le 28/11 à 9 h (inversion faible, à surveiller). C'est de la cohérence, pas de la justesse : il faut une vérité terrain.
- **Décision produit** : campagne d'influence différée tant que la story 11.5 n'a pas donné de résultat.

## Causes

1. Un seul point de mesure, au sommet (`score.py:185`).
2. Niveaux de pression trop hauts (`PRESSURE_LEVELS` = 925, 850, 800, 700) alors que la couche est vers 1000-950 hPa.
3. Niveaux situés sous le relief non filtrés.
4. Sentinelle `cloud_base = 5000` lue comme « nuages au-dessus du sommet » puis « ciel dégagé » (`score_context.py:88`, `ScoreCard.tsx:81`). 79 % des scores nuls en production.
5. Valeurs par défaut silencieuses dans `_weather_from_hourly` : champ absent ⇒ `cloud_cover_low` 0.0 ⇒ `none` ; valeur `null` ⇒ `ValueError` ⇒ 503.
6. Entrées lues au mauvais endroit : `surface_pressure` au lieu de `pressure_msl` (824 hPa au Moucherotte contre des seuils de 1 010-1 025 hPa), humidité à 2 m au sommet, inversion 850-925 fixe.

## Décisions tranchées par Alex (2026-12-07)

Objectif fixé par Alex : **un score fiable**. Ses mots : « si on voit pas le ciel = estimation de chance d'être au-dessus, si on voit le ciel (score à 0 car pas assez de nuages) ».

- [x] **D1** Le score a deux sorties, et seulement deux, côté utilisateur :
  - **une couche basse couvre la vallée** (on ne voit pas le ciel d'en bas) : le score est l'estimation de la chance d'être au-dessus depuis le sommet (`low` / `medium` / `high`, 0 à 100). Sommet pris dans le nuage ou couche au-dessus du sommet = chance faible ou nulle, sans soleil affiché ;
  - **pas assez de nuages bas** (on voit le ciel) : score 0, verdict `none`, code `none.clear_sky`. Seul ce cas affiche le soleil.
  - Pas de verdict « incertain » ni de notion de « données insuffisantes » pour l'utilisateur. Seule exception, **technique** : si une donnée critique manque réellement dans la réponse du fournisseur, la cellule est marquée **indisponible** (erreur d'affichage, sans pourcentage ni soleil), pour ne jamais afficher un faux 0. Ce n'est pas un verdict météo.
- [x] **D2** **Aucune compatibilité** avec les versions mobiles publiées (personne n'a téléchargé l'app) : le contrat de réponse peut casser, pas de mapping vers `low`, pas de période de transition. Backend 1.3.0 et mobile livrés ensemble.
- [x] **D3** Anneau automatique de 8 points à 8 km autour du sommet ; la maille la plus basse sert de vallée.
- [x] **D4** Émergence du sommet : haut de couche ≤ sommet − 150 m ET nuages bas < 30 % au sommet.
- [x] **D5** Humidité, vent et pression (`pressure_msl`) mesurés en vallée ; inversion mesurée au-dessus du haut de couche. **Changement de formule : feu vert explicite donné par Alex le 2026-12-07.**
- [x] **D6** Garder `best_match`, le comparer à `meteofrance_seamless` sur 2 semaines (story 11.5).
- [x] **D7** Cas grenoblois : indicateur T 2 m vallée vs ~850 hPa + règle brouillard (T − Td < 1 °C, HR > 95 %, vent faible). Ajouter les deux.

## Stories (ordre 11.0 → 11.1 → 11.2 → 11.3 → 11.4 → 11.5)

### 11.0 Doc — référence du score (`docs/score-reference`, repo racine, demandée par Alex le 2026-12-07)

But : qu'Alex voie et suive comment le score est calculé, version après version. **Rédigée le 2026-12-07** (V0 / backend 1.2.0, revue indépendante faite).

- [x] Créer `docs/contexte/score-fonctionnement.md` en décrivant l'algorithme **actuel** (backend 1.2.0, V0) avant toute modification.
- [x] Liste des données prises en compte : variable Open-Meteo, niveau ou altitude, point de mesure (sommet ou vallée), unité, rôle dans le calcul.
- [x] Formules : conditions bloquantes, composantes et pondérations, caps, seuils des verdicts, codes de raison.
- [x] Diagrammes Mermaid : pipeline du calcul (entrées → blocages → composantes → caps → verdict) et coupe verticale sommet / couche / vallée.
- [x] Exemple de workflow de bout en bout : demande de l'utilisateur dans l'app → `apiFetch` → endpoint `/score` → quota et JWT → cache Redis → Open-Meteo → domaine → réponse → affichage `ScoreCard`, illustré avec les vraies valeurs du **6/12/2026 12 h au Moucherotte** (0 / `none` en V0, attendu `high`).
- [x] Historique par version : tableau version backend → changement de formule → effet sur le cas du 6/12 (V0 1.2.0 pour commencer).
- [x] Liens depuis `INDEX.md`, `docs/contexte/score.md` et ce plan.

**Critère d'acceptation** : un lecteur non météorologue comprend d'où vient le score du 6/12 au Moucherotte en lisant ce seul fichier, et chaque story 11.1 à 11.4 (et toute story future qui touche la formule) met à jour ce fichier dans sa propre PR : formule, diagrammes, exemple du 6/12 rejoué et nouvelle ligne d'historique. Une story qui change la formule sans le mettre à jour n'est pas terminée.

### 11.1 Backend — plus de faux zéro (`feature/11-1-plus-de-faux-zero`)

- [ ] `WeatherData.cloud_base: int | None` (plus de sentinelle 5000 : `None` = aucune couche saturée détectée) ; plus aucune valeur par défaut dans `_weather_from_hourly`.
- [ ] Donnée critique absente ou `null` : `/score` garde son 503 `WEATHER_UNAVAILABLE` ; `/score/week` renvoie 200 et marque seulement la cellule touchée comme indisponible (`available: false`, `score: null`), au lieu de faire échouer la semaine ou d'écrire un 0. Aucune ligne `predictions` pour une cellule indisponible.
- [ ] `none.cloud_base_above_summit` disparaît : `none.clear_sky` (pas assez de nuages bas, seul cas « soleil ») et `none.overcast_summit` (couche au-dessus du sommet, score 0 sans soleil).
- [ ] Contrat de réponse cassé sans compat (D2) ; clé de cache `weather:v2:*`.
- [ ] Tests : `test_score`, `test_open_meteo`, `tests/features` (`/score/week` avec une heure incomplète ⇒ 200 + une cellule indisponible, les autres calculées), `backend/http/score.http`.
- [ ] Mettre à jour `docs/contexte/score-fonctionnement.md` (sorties, codes, historique).
- [ ] Validation : `pytest` + `make typecheck` + `make validate`.

### 11.2 Mobile — afficher le nouveau contrat (`feature/11-2-contrat-score`)

- [ ] Types alignés sur le nouveau contrat (`cloud_base` nullable, cellule indisponible) ; suppression des valeurs par défaut de `normalizeScoreResponse` ; mocks et analytics à jour.
- [ ] Cellule indisponible (trou Open-Meteo, rare et passager) : **aucun message « donnée indisponible »** (décision d'Alex, 2026-12-07). Un simple « — » discret dans la grille, sans texte, sans pourcentage ni soleil, jamais « Pas de nuages » ; heure ignorée par le meilleur créneau ; nouvel appel silencieux au prochain chargement. `cloud_base: null` n'est **pas** indisponible : c'est un ciel dégagé (`none.clear_sky`, score 0), affiché normalement. Clés i18n fr/en des nouveaux codes.
- [ ] `isSunny` basé sur le code `none.clear_sky` uniquement (plus de soleil sur une couche au-dessus du sommet ni sur une donnée absente).
- [ ] Afficher l'heure de la prévision et la zone concernée ; bump de la version du cache offline (`CACHE_VERSION`).
- [ ] Validation : `npm test` + `tsc` + `npm run validate`. Release mobile gérée par Alex, en même temps que le backend 1.3.0.

### 11.3 Backend — profil de vallée (`feature/11-3-profil-vallee`)

- [ ] Niveaux 1000, 975, 950, 925, 900, 850, 800, 700 ; `pressure_msl`, `cloud_cover`, point de rosée (Magnus).
- [ ] Filtrer les niveaux sous l'élévation de la maille + 50 m.
- [ ] `get_forecast_area(peak)` dans `WeatherProvider` : sommet + 8 points en un appel, maille la plus basse = vallée, sélection dans le service, domaine pur.
- [ ] Vérifier le quota Open-Meteo (× 9 coordonnées) ; cache `weather:v2:area:*`.
- [ ] Tests avec la fixture `tests/fixtures/open_meteo_2026-12-06_moucherotte.json`.

### 11.4 Backend — émergence du sommet (`feature/11-4-emergence-sommet`, D4, D5 et D7 validées le 2026-12-07)

- [ ] `app/domain/cloud_layer.py` : `detect_low_layer`, `summit_emerges`.
- [ ] Condition bloquante sur le haut de couche ; blocage `cloud_cover_low` lu en vallée ; composantes en vallée.
- [ ] Contexte `score.context.high.summit_emerges` `{layer_top_m, margin_m}`.
- [ ] Indicateur `valley_inversion_c` = T(850 hPa) − T 2 m vallée (> 3 °C renforce, ≤ 0 plafonne).
- [ ] Règle brouillard/stratus au sol (T − Td < 1, HR > 95 %, vent < 10 km/h ⇒ couche présente sans niveau saturé, cas du 05/12 12 h ; épaisseur inconnue ⇒ plafonné à `medium`).
- [ ] Conserver les 4 caps existants.
- [ ] Tests `test_cloud_layer` : couche fine, brouillard au sol, couche trop haute, inversion absente, sommet pris. Recette : 6/12 ⇒ `high` jamais `none` ; 26/11 couvert ; 29/11 ciel clair ; fixture 05/12 ; T − Td < 1 avec vent fort.
- [ ] Réécrire `docs/contexte/score.md`, la docstring et `CLAUDE.md`.
- [ ] Mettre à jour `docs/contexte/score-fonctionnement.md` : formules, diagrammes, exemple chiffré du 6/12 rejoué avec la nouvelle version, nouvelle ligne dans l'historique par version.

### 11.5 Backend — banc de recette (`feature/11-5-banc-recette`)

- [ ] `scripts/replay_score.py` : V0 contre V1 sur les fixtures, et contre un repère simple « couche en vallée et sommet dégagé ».
- [ ] 10 à 20 cas observés (webcams datées, validations terrain) sur Moucherotte, Revard, Chamechaude, un sommet du Jura et un col isolé ; étiqueter les images sans regarder le score.
- [ ] Comparer `best_match` et `meteofrance_seamless`.
- [ ] Mesurer mers ratées, fausses alertes, cas incertains, effectifs par bassin et par horizon ; fixer avec Alex le taux de sorties ratées acceptable.

## Plus tard (hors Epic 11, issu des audits)

- Retour terrain « As-tu vu la mer de nuages ? » : enregistrer à part l'heure et le lieu de l'observation, la prévision connue à ce moment-là et ce qui a été vu.
- Archiver chaque prévision émise (modèle, heures d'émission et de validité, raison du verdict, version de l'algorithme).
- Séparer « partir maintenant » (observations récentes, ex. METAR LFLB : 4/6 mers détectées au Revard) et « préparer demain » (bulletin figé de la veille).
- Vérifier les altitudes des points de vue (Revard : 1 506 m dans l'app, 1 530 m chez Grand Lac).
- Pourcentage chiffré seulement s'il est calibré (calibration par tranche, score de Brier), avant de l'utiliser pour les notifications.

## Workflow par story

Depuis `develop`, une branche `feature/11-x`, tests d'abord, Conventional Commits, `make validate` vert, demander à Alex avant push/PR. Toute story qui touche la formule, ses entrées ou ses sorties met à jour `docs/contexte/score-fonctionnement.md` dans la même session (critère de la story 11.0). Après merge : `sprint-status.yaml` (epic-11, 11-1 à 11-5), `epics.md`, `TODO.md`, `docs/versions.md`, ref du submodule, `INDEX.md`, `docs/roadmap/roadmap.json`. Docs de story : `backend/docs/story-11-x-*.md`, `mobile/docs/story-11-2-*.md`. Release backend 1.3.0 sur demande explicite seulement, avec 11.1 et 11.2 livrées ensemble (pas de compat, D2).

## Risques

- Faux positifs (28/11 à 9 h, cap si inversion < 1 °C).
- Relief complexe : la vallée suivie n'est pas forcément la vallée visible.
- Résolution verticale d'environ 200 m : afficher « vers 700-900 m ».
- Quota Open-Meteo × 9.

## Données rejouables

- `moucherotte-2026-12-06.json` : cas du 6 décembre, rejeu sans réseau (script dans l'audit).
- `comparaison-deux-bassins-2026-12-06.csv` et `entrees-deux-bassins-2026-12-06.json.gz` : 43 midis annotés et entrées météo figées.
