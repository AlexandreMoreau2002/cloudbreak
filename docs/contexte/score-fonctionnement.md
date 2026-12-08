# Fonctionnement du score — référence, version par version

> **Règle de maintenance (obligatoire).** Toute story qui change la formule du score, ses entrées (données météo, point de mesure) ou ses sorties (verdicts, codes, contrat de réponse, affichage) met à jour **ce fichier dans sa propre PR** : formule, diagrammes, exemple du 6/12/2026 rejoué avec la nouvelle version, ligne ajoutée dans l'[historique par version](#historique-par-version). Sans cela, la story n'est pas terminée. Les stories 11.1 à 11.4 de l'Epic 11 ([plan](../fiabilite-meteo/plan.md)) sont concernées, et toute story future qui touche au score.

**État décrit : V0, backend 1.2.0, tel que codé.** Le code lu est celui de `backend/` sur `develop` (tag v1.2.0, commit `4e98cd2`). Les fichiers du domaine, du service météo, du fournisseur Open-Meteo et de l'endpoint score sont identiques au commit de production `5f82421` cité par l'audit. Date de rédaction : 2026-12-07. Le code fait foi ; ce que disent les anciennes docs est recoupé dans [Écarts entre docs et code](#écarts-entre-docs-et-code).

Documents liés : [`score.md`](score.md) (résumé court des règles) · [lexique technique](../lexique-technique.md) · [plan Epic 11](../fiabilite-meteo/plan.md) · [audit du Moucherotte](../fiabilite-meteo/audit-moucherotte-2026-12-06.md) · [données rejouables du 6/12](../fiabilite-meteo/moucherotte-2026-12-06.json).

---

> **Story 11.4 (branche `feature/11-4-emergence-sommet`, non livrée).** Le score V1 lit la couche de nuages bas **en vallée** et vérifie que le sommet émerge ; les sections 1 à 7 ci-dessous décrivent toujours la V0 en production. Voir [Changements de la story 11.4](#changements-de-la-story-114-non-livrée) (formule, diagrammes Mermaid, cas du 6/12 rejoué : 95 / `high`).

> **Story 11.1 (branche `feature/11-1-plus-de-faux-zero`, non livrée).** Cette page décrit la V0 en production. Les encadrés « 11.1 » signalent ce qui change : plus de sentinelle 5000 (`cloud_base` peut être `null`), plus de valeur par défaut (champ absent = cellule indisponible), codes `none.clear_sky` / `none.overcast_summit`, clés Redis `v2`. Voir [Changements 11.1](#changements-de-la-story-111-non-livrée).

## 1. En une minute

Cloudbreak veut dire : « depuis ce sommet, à cette heure, verra-t-on une **mer de nuages** ? » Une mer de nuages, c'est une couche de nuages bas qui remplit la vallée, pendant que le sommet reste au soleil au-dessus.

Pour répondre, le serveur :

1. demande à Open-Meteo (service de prévision gratuit) la météo **au point du sommet** ;
2. en déduit une altitude de « base des nuages » (`cloud_base`) ;
3. applique deux **barrières** : si l'une est franchie, le score est 0 et le verdict `none` ;
4. sinon, mélange cinq critères pondérés, applique des plafonds, puis choisit un verdict : `high`, `medium` ou `low`.

Le 6/12/2026 à 12 h au Moucherotte, **la vallée de Grenoble est sous une mer de nuages** (d'après la webcam et l'audit), mais la V0 répond 0 / `none`. Raison en une phrase : la V0 mesure **seulement au sommet**, ne trouve aucune couche humide, note « base des nuages = 5 000 m » (valeur par défaut qui veut dire « rien trouvé »), et la première barrière lit « 5 000 m, c'est au-dessus du sommet, donc pas de mer de nuages ». Détail en [section 6](#6-le-cas-du-612-à-12-h--de-la-demande-à-lécran) et [section 7](#7-pourquoi-la-v0-se-trompe-le-612).

Vocabulaire minimal (le reste est dans le [lexique](../lexique-technique.md)) :

- **hPa (hectopascal)** : unité de pression. Plus on monte, plus la pression baisse. 1 000 hPa ≈ le niveau de la mer ; 925 hPa ≈ 800 m ; 850 hPa ≈ 1 500 m ; 700 hPa ≈ 3 000 m.
- **Niveau de pression** : Open-Meteo donne la météo à des pressions fixes (925, 850…) plutôt qu'à des altitudes fixes. Il fournit aussi l'altitude réelle de chaque niveau (`geopotential_height`).
- **Point de rosée (Td)** : température à laquelle l'air devient saturé et forme un nuage. Si `T − Td` est proche de 0, l'air est presque un nuage.
- **Humidité relative (RH)** : à quel point l'air est chargé en eau, en %. 100 % = saturé.
- **Inversion thermique** : situation inhabituelle où l'air est plus chaud en altitude qu'en dessous. Elle agit comme un couvercle qui garde le nuage bas dans la vallée.
- **Couverture de nuages bas (`cloud_cover_low`)** : part du ciel couverte par des nuages bas selon le modèle, en %.
- **Maille** : la case de la grille du modèle météo (de l'ordre de quelques kilomètres) qui représente un lieu.
- **Cache** : mémoire temporaire pour ne pas redemander la même chose.

---

## 2. Données prises en compte (V0)

Tout est demandé **à un seul point : les coordonnées du sommet** (`backend/app/api/v1/endpoints/score.py:185`, `:288`), avec `wind_speed_unit=kmh` et `timezone=Europe/Paris` (`open_meteo.py:92-100`). Open-Meteo répond pour la maille la plus proche et choisit son modèle (« sélection automatique », `best_match`). Au Moucherotte, la maille renvoyée est à 1 862 m, environ 2,8 km au sud-ouest du sommet (audit).

> **11.1 :** plus aucune valeur par défaut. Une variable absente, hors tableau, `null` ou non numérique lève `WeatherDataIncompleteError(champ)` ; `/score` répond 503 `WEATHER_UNAVAILABLE`, `/score/week` marque seulement la cellule `available: false`. La colonne « Défaut si absente » ci-dessous décrit la V0.

Normalisation : `OpenMeteoProvider._weather_from_hourly` (`open_meteo.py:114-154`). La fonction `value()` renvoie la **valeur par défaut** si la variable est absente de la réponse ou si l'heure dépasse la taille du tableau ; si la valeur est présente mais n'est pas un nombre (par exemple `null`), elle lève `ValueError` (`open_meteo.py:118-125`), ce qui donne un 503 `WEATHER_UNAVAILABLE` côté endpoint.

| Variable Open-Meteo | Niveau / altitude | Point de mesure | Unité | Champ `WeatherData` | Rôle dans le calcul | Défaut si absente |
|---|---|---|---|---|---|---|
| `relative_humidity_2m` | 2 m au-dessus du sol | **sommet** | % | `humidity` | composante humidité (20 %) | 70.0 |
| `wind_speed_10m` | 10 m | **sommet** | km/h | `wind_speed` | composante vent (15 %) ; cap vent ≥ 20 km/h | 15.0 |
| `surface_pressure` | pression au sol de la maille (pas ramenée au niveau de la mer) | **sommet** | hPa | `pressure` | composante pression (10 %) | 1013.0 |
| `temperature_2m` | 2 m | **sommet** | °C | `temperature_2m` | stockée, **non utilisée** dans le calcul | 5.0 |
| `cloud_cover_low` | couche basse de nuages (brouillard inclus) | **sommet** | % | `cloud_cover_low` | barrière n°2 (< 45 %) ; cap (< 55 %) ; condition de `high` (≥ 55 %) | 0.0 |
| `temperature_925hPa` | niveau 925 hPa | **sommet** | °C | `temperature_925hpa` | inversion (T850 − T925) ; caps ; verdict `high` | 5.0 |
| `temperature_850hPa` | niveau 850 hPa | **sommet** | °C | `temperature_850hpa` | inversion (T850 − T925) ; caps ; verdict `high` | 8.0 |
| `temperature_{p}hPa`, p ∈ {925, 850, 800, 700} | niveau p | **sommet** | °C | `pressure_levels[].temperature_c` | détecteur de base des nuages (via `T − Td`) | 0.0 |
| `relative_humidity_{p}hPa` | niveau p | **sommet** | % | `pressure_levels[].relative_humidity` | détecteur de base des nuages (RH ≥ 88) | 0.0 |
| `geopotential_height_{p}hPa` | altitude réelle du niveau p au-dessus de la mer, en m | **sommet** | m | `pressure_levels[].altitude_m` (tronqué en entier) | altitude renvoyée comme `cloud_base` ; tri des niveaux | 0.0 |
| `dew_point_{p}hPa` | niveau p | **sommet** | °C | `pressure_levels[].dew_point_spread` = T − Td | détecteur de base des nuages (T − Td < 2) | 0.0 |

Précisions :

- Les quatre niveaux sont `PRESSURE_LEVELS = [925, 850, 800, 700]` (`open_meteo.py:36`). Les niveaux 1 000, 975 et 950 hPa ne sont pas demandés.
- La liste de variables demandées est construite par `_hourly_variables()` (`open_meteo.py:60-82`).
- Le mois (`month`) vient de la date demandée, pas d'Open-Meteo ; il sert uniquement à un message d'été (`score_context.py:137`).
- Aucun filtre n'écarte les niveaux situés **sous le relief** : au Moucherotte, 925 et 850 hPa sont plus bas que la maille (voir [section 6](#6-le-cas-du-612-à-12-h--de-la-demande-à-lécran)).
- Les valeurs par défaut sont silencieuses : une variable manquante est remplacée sans erreur ni trace. Exemple : `cloud_cover_low` manquant devient 0.0, donc la barrière n°2 donne `none`.

---

## 3. Formules

### 3.1 Estimer `cloud_base` (méthode « Skew-T »)

`_estimate_cloud_base_skewt` (`open_meteo.py:41-52`) :

1. trie les quatre niveaux par altitude croissante ;
2. renvoie l'altitude du **premier** niveau qui vérifie à la fois `RH ≥ 88 %` (`CLOUD_RH_THRESHOLD`, ligne 33) **et** `T − Td < 2 °C` (`CLOUD_DEWPOINT_SPREAD_MAX`, ligne 34) ;
3. si aucun niveau ne convient, renvoie la **sentinelle 5000** (`open_meteo.py:52`).

> **11.1 :** la sentinelle 5000 disparaît. Aucun niveau saturé donne `cloud_base = null` (`int | None`), qui ne veut dire ni ciel clair ni altitude.

Un niveau n'est donc « nuageux » que si l'air y est quasiment saturé. La sentinelle 5000 veut dire « aucune couche saturée trouvée parmi 925, 850, 800 et 700 hPa » ; ce n'est pas une altitude mesurée. Mais la suite du calcul la traite comme une vraie altitude (5 000 m, au-dessus de tous les sommets).

### 3.2 Les deux conditions bloquantes (« barrières »)

Dans `calculate_score` (`score.py:90`). Si l'une est vraie, le calcul s'arrête : score 0, verdict `none`, composantes toutes à 0.0 (`_zero_conditions`, `score_components.py:144`).

| N° | Condition | Constante | Code | Sens voulu |
|---|---|---|---|---|
| 1 | `cloud_base >= peak_altitude` | altitude du sommet (base de données) | `score.py:108` | les nuages sont au niveau ou au-dessus du sommet |
| 2 | `cloud_cover_low < 45.0` | `CLOUD_COVER_LOW_BLOCKING_THRESHOLD`, `score_components.py:15` | `score.py:117` | couche trop fragmentée |

La barrière n°1 est testée avant la n°2. Avec la sentinelle 5000, elle se déclenche toujours (aucun sommet n'atteint 5 000 m).

> **11.1 :** barrière n°1 = `cloud_base is None or cloud_base >= peak_altitude`. Seuls les codes changent (voir 3.6) ; scores et verdicts numériques sont identiques à la V0 (table de non-régression de 672 cas).

### 3.3 Les cinq composantes (chacune entre 0.0 et 1.0)

| Composante | Poids | Fonction | Règle | Constantes |
|---|---|---|---|---|
| base des nuages | 0.35 | `_cloud_base_component` (`score_components.py:77`) | 1.0 si `cloud_base ≤ sommet − 200 m` ; 0.0 si `cloud_base ≥ sommet + 500 m` ; interpolation linéaire entre les deux | `CLOUD_BASE_OPTIMAL_MARGIN = 200`, `CLOUD_BASE_MAX_MARGIN = 500` |
| humidité | 0.20 | `_humidity_component` (`:100`) | `(humidité − 60) / (95 − 60)` borné à [0, 1] | `HUMIDITY_MIN = 60`, `HUMIDITY_MAX = 95` |
| vent | 0.15 | `_wind_component` (`:109`) | 1.0 si ≤ 5 km/h ; 0.0 si ≥ 30 km/h ; linéaire entre les deux | `WIND_MIN = 5`, `WIND_MAX = 30` |
| inversion | 0.20 | `_inversion_component` (`:122`) | `delta = T850 − T925` ; `(delta + 3) / (5 + 3)` borné à [0, 1] (0.0 si delta ≤ −3 °C, 1.0 si delta ≥ +5 °C) | `INVERSION_ABSENT = -3`, `INVERSION_STRONG = 5` |
| pression | 0.10 | `_pressure_component` (`:135`) | `(pression − 1010) / (1025 − 1010)` borné à [0, 1] | `PRESSURE_LOW = 1010`, `PRESSURE_HIGH = 1025` |

Poids : `WEIGHT_CLOUD_BASE`, `WEIGHT_HUMIDITY`, `WEIGHT_WIND`, `WEIGHT_INVERSION`, `WEIGHT_PRESSURE` (`score_components.py:45-49`). Leur somme vaut 1.0.

Score brut : `0.35·base + 0.20·humidité + 0.15·vent + 0.20·inversion + 0.10·pression` (`score.py:131-137`), puis `final = round(min(1.0, brut) × 100)` (`score.py:139`).

### 3.4 Les quatre plafonds (« caps »)

`_apply_score_caps` (`score_components.py:155-180`) est appelé juste après (`score.py:140`). Pour chaque plafond actif, le score devient `min(score_actuel, min(plafond_absolu, round(score_brut × facteur)))`. Le facteur s'applique au score brut entier calculé avant plafonds, pas au score déjà plafonné.

| N° | Condition | Plafond absolu | Facteur | Constantes |
|---|---|---|---|---|
| 1 | `T850 ≤ T925` (pas d'inversion) | 39 | × 0.55 | `NO_INVERSION_SCORE_CAP`, `NO_INVERSION_SCORE_FACTOR` |
| 2 | `cloud_base > sommet − 150 m` | 55 | × 0.78 | `HIGH_CLOUD_BASE_SCORE_CAP`, `HIGH_CLOUD_BASE_SCORE_FACTOR`, `HIGH_MIN_MARGIN_BELOW_SUMMIT = 150` |
| 3 | `cloud_cover_low < 55 %` | 55 | × 0.82 | `LOW_CLOUD_COVER_SCORE_CAP`, `LOW_CLOUD_COVER_SCORE_FACTOR`, `HIGH_MIN_LOW_CLOUD_COVER = 55` |
| 4 | `wind_speed ≥ 20 km/h` (seuil écrit en dur, `:174`) | 39 | × 0.60 | `STRONG_WIND_SCORE_CAP`, `STRONG_WIND_SCORE_FACTOR` |

### 3.5 Les verdicts

`score.py:142-152`.

| Verdict | Condition |
|---|---|
| `none` | une barrière franchie (score 0) |
| `high` | `score ≥ 70` **ET** `T850 > T925` **ET** `cloud_base ≤ sommet − 150 m` **ET** `cloud_cover_low ≥ 55 %` |
| `medium` | sinon, si `score ≥ 40` (un score ≥ 70 qui ne remplit pas toutes les conditions de `high` tombe ici) |
| `low` | `score < 40` |

### 3.6 Codes de raison et de contexte

Le backend renvoie des **codes** (clés de traduction) et le mobile les traduit (`mobile/src/locales/fr.ts`, `en.ts`). Le code `label_code` vient du verdict : `score.label.high | medium | low | none` (`score_context.py:27-32`). Le `context_code` est choisi par `_context_payload` (`score_context.py:82-140`) :

| Verdict | Condition (dans l'ordre testé) | `context_code` | Paramètres | Texte français affiché |
|---|---|---|---|---|
| `none` | `cloud_base ≥ sommet` (`:89`) — V0 ; **11.1 : remplacé par les deux lignes `clear_sky` / `overcast_summit` ci-dessous** | `score.context.none.cloud_base_above_summit` | — | « Pas de nuages aujourd'hui : ciel dégagé, profite bien du soleil. » |
| `none` | `cloud_cover_low < 45` (`:91`) | `score.context.none.low_cloud_cover` | — | « …ciel trop dégagé pour former une vraie couche nuageuse. » |
| `none` (11.1) | `cloud_cover_low < 45` (prioritaire, même si `cloud_base` est null) | `score.context.none.clear_sky` | — | « Pas de nuages aujourd'hui : ciel dégagé… » |
| `none` (11.1) | `cloud_cover_low ≥ 45` et (`cloud_base` null ou ≥ sommet) | `score.context.none.overcast_summit` | — | sommet pris dans la couche ou nuages au-dessus |
| `high` | `T850 > T925` (toujours vrai pour un `high`) | `score.context.high.stable_window` | `cloud_base_gap_m` | « Conditions favorables : la base nuageuse reste sous le sommet de X m. » |
| `high` | (inversion absente : inatteignable, `high` l'exige) | `score.context.high.favorable_window` | — | « …la couche est bien placée… » |
| `medium` | composante la plus faible = inversion et `T850 ≤ T925` | `score.context.medium.no_inversion` | — | « Scénario limite : l'inversion reste trop faible… » |
| `medium` | la plus faible = base et `cloud_base > sommet − 150` | `score.context.medium.cloud_base_close` | `cloud_base_gap_m` | « …la base nuageuse reste à X m sous le sommet. » |
| `medium` | la plus faible = vent et vent ≥ 20 | `score.context.medium.wind_fragile` | — | « …le vent fragilise encore la couche. » |
| `medium` | autre | `score.context.medium.borderline_window` | — | « …possible mais fragile. » |
| `low` | la plus faible = vent et vent ≥ 20 | `score.context.low.wind_dispersion` | — | « …le vent disperse la couche. » |
| `low` | la plus faible = humidité et humidité < 70 | `score.context.low.humidity_too_low` | — | « …l'air reste trop sec… » |
| `low` | la plus faible = inversion et `T850 ≤ T925` | `score.context.low.no_inversion` | — | « …pas d'inversion thermique… » |
| `low` | la plus faible = pression et pression < 1015 | `score.context.low.pressure_too_low` | — | « …l'anticyclone est trop faible. » |
| `low` | la plus faible = base et `cloud_base > sommet − 100` | `score.context.low.cloud_base_too_high` | — | « …la couche nuageuse reste trop haute. » |
| `low` | `score < 20` et mois ∈ {6, 7, 8} | `score.context.low.sunny_clear` | `clear_sky_altitude_m` = 2400 (en dur, `:138`) | « Pas de nuages, ciel parfaitement dégagé au-dessus de 2400 m ☀️ » |
| `low` | autre | `score.context.low.conditions_too_marginal` | — | « …conditions trop limites… » |

« Composante la plus faible » : minimum des cinq composantes, ex æquo départagés par ordre alphabétique du nom (`score_context.py:99-109`). Un `low` dont le texte d'interface commence par « Pas de nuages aujourd'hui » (`mobile/src/locales/fr.ts:20-40`) est un texte d'interface un peu trompeur : il décrit un score faible, pas l'absence de nuages.

Autres champs de présentation (`build_score_presentation`, `score_context.py:259`) : `stability_hours` (`:150-169` : 6 ou 8 pour `none` selon que la couverture basse atteint 55 %, sinon 48, 36, 18 ou 8), heure du lever du soleil et fenêtre optimale autour (`:172-238`), et `cloud_layer_viz` (le profil des 4 niveaux pour le dessin).

---

## 4. Diagrammes

### 4.1 Pipeline du calcul

```mermaid
flowchart TD
    A["Open-Meteo : météo au point du sommet"] --> B["_weather_from_hourly : champ absent = WeatherDataIncompleteError, cellule indisponible (11.1)"]
    B --> C["Skew-T : cloud_base = 1er niveau parmi 925, 850, 800, 700 hPa avec RH 88 pour cent ou plus et T moins Td sous 2 degrés"]
    C -->|"aucun niveau"| C2["cloud_base = null (11.1, V0 : 5000)"]
    C -->|"niveau trouvé"| D{"Barrière 1 : cloud_base supérieur ou égal au sommet ?"}
    C2 --> D
    D -->|"oui"| Z["score 0, verdict none, code overcast_summit (V0 : cloud_base_above_summit)"]
    D -->|"non"| E{"Barrière 2 : cloud_cover_low inférieur à 45 pour cent ?"}
    E -->|"oui"| Z2["score 0, verdict none, code clear_sky (V0 : low_cloud_cover)"]
    E -->|"non"| F["5 composantes : base 0.35, humidité 0.20, inversion 0.20, vent 0.15, pression 0.10"]
    F --> G["score brut = somme pondérée, arrondi sur 100"]
    G --> H["4 caps : pas d'inversion 39, base proche 55, couverture sous 55 pour cent 55, vent 20 km/h ou plus 39"]
    H --> I{"Verdict"}
    I -->|"70 ou plus et 3 conditions de high"| V1["high"]
    I -->|"40 ou plus"| V2["medium"]
    I -->|"moins de 40"| V3["low"]
```

### 4.2 Coupe verticale : où la V0 mesure, où est la couche le 6/12

Altitudes au-dessus de la mer. Valeurs : maille du sommet et niveaux 925/850 hPa d'après le JSON du 6/12 12 h ; couche et vallée d'après l'audit (modèle, estimation à ± 200 m).

```mermaid
flowchart TB
    subgraph SOMMET["Colonne du sommet : seul endroit interrogé par la V0"]
        S1["Maille du sommet : 1862 m, pression au sol 824 hPa, couverture basse 0 pour cent"]
        S2["Niveau 700 hPa : 3173 m, sec"]
        S3["Niveau 800 hPa : 2101 m, sec"]
        S4["Niveau 850 hPa : 1606 m, SOUS le relief, RH 39 pour cent"]
        S5["Niveau 925 hPa : 915 m, SOUS le relief, RH 46 pour cent"]
        S2 --> S3 --> S1 --> S4 --> S5
    end
    subgraph VALLEE["Colonne de Grenoble : jamais interrogée par la V0"]
        V1["Sec au-dessus de 925 m : ciel bleu, le sommet émerge"]
        V2["Couche de nuages bas : environ 707 à 925 m, couverture basse 93 pour cent"]
        V3["Niveaux 1000, 975 et 950 hPa saturés : 294, 497 et 707 m"]
        V4["Fond de vallée Grenoble : 215 m"]
        V1 --> V2 --> V3 --> V4
    end
    SOMMET -. "la V0 ne voit pas la couche : 5000 m, aucune détection" .-> VALLEE
```

À lire : au sommet, les deux niveaux utiles (925 et 850 hPa) sont **dans la roche**, donc leurs valeurs ne décrivent pas de l'air réel. La couche humide est en dessous de 925 hPa, là où la V0 ne regarde pas (elle ne demande ni 1 000, ni 975, ni 950 hPa).

### 4.3 Workflow de bout en bout

```mermaid
sequenceDiagram
    participant U as Utilisateur
    participant H as useWeekData (mobile)
    participant A as apiFetch
    participant E as Endpoint score week
    participant D as Dépendances JWT et quota
    participant R as Cache Redis
    participant O as Open-Meteo
    participant M as Domaine score
    participant C as ScoreCard

    U->>H: ouvre la page d'accueil, sommet choisi
    H->>H: lit le cache AsyncStorage, TTL 3 h
    H->>A: fetchWeekScores
    A->>E: GET /api/v1/score/week, Bearer JWT
    E->>D: JWT validé localement, rate limit 12 par minute, quota
    D-->>E: utilisateur accepté
    E->>R: clé weather:week:v1 du sommet et de la date
    alt cache présent
        R-->>E: 63 cellules météo
    else cache absent
        E->>O: 1 appel pour 7 jours, au point du sommet
        O-->>E: tableaux horaires
        E->>R: stockage 30 min
    end
    E->>M: calculate_score pour chaque cellule, 63 fois
    M-->>E: score, verdict, cloud_base, composantes
    E-->>A: JSON by_date
    A-->>H: normalizeScoreResponse
    H-->>C: score de la date et de l'heure choisies
    C-->>U: pourcentage, libellé, message, dessin
```

---

## 5. Workflow de bout en bout, étape par étape

Fichiers et lignes de la V0 (le 6/12/2026, l'écran d'accueil utilise `/score/week`, pas `/score`).

1. **Demande dans l'app.** La page d'accueil (`mobile/src/app/(tabs)/index.tsx:82`) appelle `useWeekData(sommet, token)` (`mobile/src/hooks/useWeekData.ts:76`). Le hook lit d'abord le cache local `AsyncStorage` (clé `cache:weekdata:v5:{sommet}:{aujourd'hui}`, durée 3 h, lignes 31-32 et 137-161) ; si le cache est valide, il l'affiche sans réseau. Il vérifie aussi la connexion (`NetInfo`).
2. **`apiFetch`.** `fetchWeekScores` (`mobile/src/services/api/score.ts:108`) appelle `apiFetch('/api/v1/score/week', token, {peak_id, start_date})` (`mobile/src/services/fetchService.ts:48`) : requête GET, en-tête `Authorization: Bearer {jwt Supabase}`, identifiant d'installation `X-Cloudbreak-Installation-Id`, délai maximum 10 s.
3. **Endpoint.** `get_score_week` (`backend/app/api/v1/endpoints/score.py:257`) : valide `start_date` (±1 jour autour d'aujourd'hui UTC, ligne 154) et l'existence du sommet (404 `PEAK_NOT_FOUND` sinon). L'endpoint unitaire `GET /api/v1/score` (`:169`) fait la même chose pour une seule heure et n'est pas utilisé par l'accueil.
4. **JWT et quota.** Le JWT est validé localement par clé publique (`get_current_user`, `backend/app/core/dependencies.py:131`), sans appel à Supabase. Puis `RateLimitService.check_score_week` : 12 lectures par minute et par utilisateur (`rate_limit.py:11`, `:50`). Puis `check_quota` (`dependencies.py:235`) : Premium actif = passage libre ; sinon Free = **1 sommet distinct par jour**, stocké dans un ensemble Redis `quota:{user}:{date}` qui expire à minuit UTC (`quota.py:64`, `:88`) ; les sessions anonymes ont en plus une limite par IP (60 par fenêtre) et un quota par installation. Dépassement : 429 `QUOTA_EXCEEDED`. Tous les créneaux d'un sommet déjà débloqué passent.
5. **Cache Redis.** `WeatherService.get_week_forecast` (`backend/app/services/weather.py:69`) : clé `weather:week:v1:{lat}:{lng}:{date_début}`, durée de vie `CACHE_TTL = 1800` s soit 30 minutes (`:23`). Pour l'endpoint unitaire : clé `weather:{lat}:{lng}:{date}:{heure}` (`:56`), même durée.
6. **Open-Meteo.** En cas de cache absent, `OpenMeteoProvider.get_week_forecast` (`open_meteo.py:176`) fait **un seul appel** pour les 7 jours, au point (lat, lng) du sommet, puis extrait les neuf heures utiles `WEEK_HOURS = (6, 8, 10, 12, 14, 16, 18, 20, 22)` (`score.py:67`), soit 63 cellules. Une panne ou une valeur invalide donne 503 `WEATHER_UNAVAILABLE` pour toute la semaine (`score.py:299-307`).
7. **Domaine.** Pour chaque cellule : `calculate_score(weather, altitude_du_sommet)` puis `build_score_presentation` (`score.py:315-323`), comme décrit en [section 3](#3-formules).
8. **Réponse JSON.** `ScoreResponse` (`backend/app/schemas/score.py`) : `score`, `verdict`, `label_code`, `context_code`, `context_params`, `cloud_base`, `conditions` (cinq composantes et valeurs brutes), `cloud_layer_viz`, `prediction_id`, etc., regroupé en `{"by_date": {date: {heure: ScoreResponse}}}`. Les 63 cellules sont aussi enregistrées dans la table `predictions` (`score.py:347-349`). Une erreur d'enregistrement est journalisée mais ne fait pas échouer la réponse.
9. **Normalisation mobile.** `normalizeWeekPayload` puis `normalizeScoreResponse` (`mobile/src/services/mockData/score.ts:86`) : champs absents remplacés par des défauts (`score` 0, `verdict` `none`, `cloud_base` 0…), libellé et message traduits depuis `label_code` et `context_code`. La semaine est mise en cache local 3 h.
10. **Affichage `ScoreCard`** (`mobile/src/components/score-card/ScoreCard.tsx`). Le pourcentage est `score.score`. Le libellé vient de `label_code` (« Pas de nuages » pour `none`). Le message est le texte du `context_code`. **Le dessin de ciel dégagé** (soleil) est activé par `isSunny={hideCloudInViz}` (ligne 165) avec `hideCloudInViz = (verdict === 'none')` (ligne 82) : **tout verdict `none` affiche le soleil**, quelle qu'en soit la cause. La ligne 81 (`isSunny = none && cloud_base > peak_altitude`) ne sert qu'à choisir le libellé de secours « Dégagé » quand aucun libellé serveur n'existe ; avec la sentinelle 5000, elle est vraie dans tous les cas `none` du 6/12. Les tuiles du jour de la bande hebdomadaire (`WeekStrip`) prennent le **maximum** des neuf scores du jour (`computeBestByDate`, `useWeekData.ts:51`).

---

## 6. Le cas du 6/12 à 12 h : de la demande à l'écran

Source : relevé figé `docs/fiabilite-meteo/moucherotte-2026-12-06.json`, appel Open-Meteo fait le 6/12 à 12 h 41 (heure de Paris : 11 h 41 UTC), requête aux coordonnées du sommet 45.147603 N / 5.639453 E, sommet à 1 901 m. **J'ai rejoué le calcul** en appelant `OpenMeteoProvider._weather_from_hourly` et `calculate_score` du backend 1.2.0 sur ce relevé, sans réseau. Les neuf créneaux (6 h à 22 h) redonnent bien 0 / `none` / `cloud_base 5000`, comme la production.

### Étape A : entrées brutes pour 12 h (valeurs du JSON)

| Variable | Valeur le 6/12 à 12 h | Remarque |
|---|---|---|
| `temperature_2m` | 1.9 °C | non utilisée |
| `relative_humidity_2m` | 71 % | composante humidité |
| `wind_speed_10m` | 6.5 km/h | vent faible |
| `surface_pressure` | 824.1 hPa | pression **au sol de la maille**, pas au niveau de la mer (1 033,4 hPa selon l'audit) |
| `cloud_cover_low` | **0 %** | la maille du sommet est sans nuages bas |
| 925 hPa | T 7.5 °C, RH 46 %, altitude 915.98 m, Td −3.4 °C | sous la maille (1 862 m) |
| 850 hPa | T 5.3 °C, RH 39 %, altitude 1 606 m, Td −7.5 °C | sous la maille |
| 800 hPa | T 2.7 °C, RH 36 %, altitude 2 101 m, Td −11.0 °C | sec |
| 700 hPa | T −2.4 °C, RH 32 %, altitude 3 173 m, Td −16.8 °C | sec |

### Étape B : `cloud_base`

Les quatre niveaux, triés par altitude (915, 1 606, 2 101, 3 173 m), ont tous une humidité de 32 à 46 % (il en faut ≥ 88 %) et un écart `T − Td` de 10,9 à 14,4 °C (il faut < 2 °C). Aucun ne convient : **`cloud_base = 5000`** (sentinelle).

### Étape C : barrière déclenchée

Barrière n°1 : `5000 ≥ 1901`, **vraie**. Le calcul s'arrête là, **avant** même de regarder la couverture basse. Résultat rejoué : `score = 0`, `verdict = none`, `cloud_base = 5000`, les cinq composantes à 0.0 (le calcul des composantes n'a pas lieu). Codes : `label_code = score.label.none`, `context_code = score.context.none.cloud_base_above_summit`, `stability_hours = 6`.

À noter : même la barrière n°2 aurait bloqué, car `cloud_cover_low = 0 < 45`. Deux causes indépendantes donnent donc 0 : il faut corriger les deux (rejeu : `cloud_base = 294` avec la couverture à 0 % donne toujours 0 ; `cloud_base = 5000` avec une couverture de 93 % donne toujours 0).

### Étape D : réponse JSON et affichage

La cellule 12 h de la réponse contient `score: 0`, `verdict: "none"`, `cloud_base: 5000`, `peak_altitude: 1901`, `humidity_pct: 71`, `wind_speed_kmh: 6.5`, `inversion_delta_c: -2.2` (5.3 − 7.5), `inversion_detected: false`, `pressure_hpa: 824.1`, `cloud_cover_low_pct: 0`. Le mobile affiche : « 0 % », « PAS DE NUAGES », le message « Pas de nuages aujourd'hui : ciel dégagé, profite bien du soleil. » et le **dessin de ciel dégagé** (soleil), parce que le verdict est `none`. La tuile du jour dans la bande hebdomadaire affiche le maximum des neuf scores du 6/12, soit 0.

### Étape E : ce qui se serait passé avec la bonne couche (essai de contrôle, rejeu hypothétique)

Rejeu avec les données du sommet, mais en forçant `cloud_base = 294` m (altitude du premier niveau saturé au-dessus de Grenoble, d'après l'audit) **et** `cloud_cover_low = 93 %` (valeur de Grenoble, d'après l'audit) : la V0 donne **31 / `low`**, avec les composantes base 1.0, humidité 0.314, vent 0.94, inversion 0.1, pression 0.0. Les entrées lues au sommet continuent à tirer le score vers le bas : pression au sol de 824 hPa contre des seuils de 1 010 à 1 025 (composante 0), inversion mesurée entre deux niveaux enterrés (delta −2,2 °C, plafond n°1 actif). Le résultat attendu pour la recette reste `high`, environ 95 (prototype V1, cf. [plan](../fiabilite-meteo/plan.md)). Les valeurs 80 et 82 / 100 citées dans l'audit (injection du profil de Grenoble ou de Claix dans les autres données) viennent de l'audit et n'ont pas été rejouées ici.

### Étape F : la réalité ce jour-là (audit, non recalculée ici)

Le même jour à 12 h, selon l'audit, le modèle prévoit 93 à 100 % de couverture basse sur Grenoble et la plaine de Claix, une transition humide/sèche entre 707 et 924 m, et la webcam du Vertige des Cimes montre une mer de nuages continue avec du ciel bleu au-dessus. La visibilité exactement au point coté 1 901 m n'a pas été observée directement.

---

## 7. Pourquoi la V0 se trompe le 6/12

Chaque cause du [plan](../fiabilite-meteo/plan.md#causes) correspond à une étape du calcul. Les corrections sont décidées (D1 à D7 du plan) et ne sont pas décrites ici.

| Cause du plan | Étape concernée | Effet le 6/12 |
|---|---|---|
| 1. Un seul point de mesure, au sommet | Entrées : tout est demandé aux coordonnées du sommet (`endpoints/score.py:185`, `:288`). | La maille du sommet dit 0 % de nuages bas ; Grenoble, dans le bassin observé depuis le sommet (de l'autre côté de la crête par rapport à la maille renvoyée, à 2,8 km au sud-ouest), en dit 93 à 100 %. La couche n'est jamais interrogée. Barrière n°2 aussi déclenchée. (D3, D5) |
| 2. Niveaux de pression trop hauts | Skew-T : `PRESSURE_LEVELS = [925, 850, 800, 700]` (`open_meteo.py:36`). | La couche saturée est vers 1 000-950 hPa (294 à 707 m) ; le premier niveau examiné (925 hPa) est déjà au-dessus. (11.3) |
| 3. Niveaux sous le relief non filtrés | Skew-T et inversion : aucun filtre sur l'altitude de la maille. | Au sommet, 925 et 850 hPa sont enterrés : leur humidité et leur température sont fictives, mais servent au détecteur et à l'inversion. (11.3) |
| 4. Sentinelle `cloud_base = 5000` lue comme « nuages au-dessus du sommet », puis « ciel dégagé » | Barrière n°1 (`score.py:108`), code de contexte (`score_context.py:88-90`), affichage (`ScoreCard.tsx:81`, `:82`, `:165`). | « Rien trouvé » devient « base à 5 000 m », donc score 0, message « profite du soleil » et dessin de soleil. 79 % des scores nuls en production (audit). (D1, 11.1, 11.2) |
| 5. Valeurs par défaut silencieuses dans `_weather_from_hourly` | Normalisation (`open_meteo.py:118-151`). | Pas en cause le 6/12 (tous les champs étaient présents), mais un champ absent donne `cloud_cover_low` 0.0, donc `none`, et un `null` donne un 503. (11.1) |
| 6. Entrées lues au mauvais endroit | Composantes : `surface_pressure` au lieu de la pression ramenée au niveau de la mer ; humidité à 2 m au sommet ; inversion fixe 850-925. | Si la couche était trouvée, pression 824 hPa donne une composante à 0, et l'inversion est calculée entre deux niveaux enterrés (delta −2,2 °C) : 31 / `low` au lieu de `high` (étape E). (D5, D7, 11.4) |

---

## Changements de la story 11.1 (non livrée)

**Sorties** (`/score`, `/score/week`) : toute cellule porte `available`.

- Disponible : `available: true`, mêmes champs qu'avant ; `cloud_base`, `conditions.cloud_base_m` et `cloud_layer_viz.cloud_base` peuvent valoir `null`.
- Indisponible (semaine seulement) : `{"available": false, "score": null, "reason_code": "score.unavailable.weather_incomplete", "missing_field": "<champ>"}`. Aucune ligne `predictions` n'est écrite ; les autres cellules sont calculées normalement.
- `/score` avec donnée critique manquante : 503 `{"detail": ..., "code": "WEATHER_UNAVAILABLE"}`.

**Pipeline** : Open-Meteo -> `_weather_from_hourly` (sans défaut) -> `cloud_base` Skew-T (`None` si aucun niveau saturé) -> barrières -> composantes -> caps -> verdict. Une cellule incomplète sort du pipeline avant le score.

**Cache** : clés `weather:v2:{lat}:{lng}:{date}:{hour}` et `weather:week:v2:{lat}:{lng}:{start}` (plus aucune entrée 5000 relue). Une cellule indisponible est sérialisée avec `missing_field`.

**Champs critiques** : tout champ utilisé par le calcul. `temperature_2m` n'en fait plus partie (`float | None`, non utilisé ; il redeviendra critique avec la 11.4). Les niveaux 800 et 700 hPa restent stricts (un niveau manquant pourrait masquer une couche saturée). Un horodatage manquant ou `null` rend seulement sa cellule indisponible (`missing_field: "time"`). `/score` repère aussi l'heure par son horodatage (plus par l'index), ce qui corrige les jours de changement d'heure et aligne `/score` sur `/score/week`. PostHog : `score_week_calculated` ajoute `unavailable_count`.

**TTL de la semaine** : 1 800 s si complète, 120 s dès qu'une cellule est indisponible.

**Base de données** : `predictions.cloud_base` devient nullable (migration `f3a4b5c6d7e8`).

**Le cas du 6/12 (Moucherotte, 12 h)** : toujours **0 / `none`**, car la couverture basse vaut 0 % et `cloud_base` n'est toujours pas corrigé ; mais le code devient `score.context.none.clear_sky` et `cloud_base` vaut `null` au lieu de 5000. La vraie correction (profil de vallée, émergence du sommet) vient en 11.3 / 11.4.

Détail et exemples JSON : `backend/docs/story-11-1-plus-de-faux-zero.md`.

---

## Changements de la story 11.3 (non livrée)

Aucun changement de formule, de poids, de seuil ni de plafond : `score*.py` est intouché. La story ne fait que **récupérer les données** que la 11.4 utilisera. Le contrat de réponse est inchangé.

**Données** (fournisseur Open-Meteo) : 8 niveaux de pression (1000, 975, 950, 925, 900, 850, 800, 700 hPa, au lieu de 925 à 700), plus `pressure_msl`, `cloud_cover` et le point de rosée à 2 m. Le point de rosée des niveaux est calculé par Magnus (écart maximal 0,126 °C avec Open-Meteo sur le relevé du 6/12, très en dessous du seuil de 2 °C), ce qui économise 8 variables par point. 31 variables par point (21 avant).

**Niveaux sous le sol** : un niveau dont l'altitude est inférieure à l'altitude de la maille + 50 m est écarté (le modèle l'extrapole). Ce n'est pas une donnée manquante. Une vraie donnée critique absente reste une erreur (`WeatherDataIncompleteError`) ou une cellule indisponible.

**Profil de vallée** : un seul appel Open-Meteo pour une zone de 9 mailles, le sommet et 8 points à 8 km (un tous les 45 degrés, le premier au nord). La vallée est la maille de plus basse altitude (le sommet est candidat), choisie dans le service. Seuls le sommet et la vallée doivent être complets ; une maille de l'anneau incomplète est ignorée. Cache `weather:v2:area:{lat}:{lng}:{date}:{hour}` et `weather:v2:area:week:{lat}:{lng}:{start}` (zone réduite sommet + vallée), TTL 1 800 s, 120 s si une cellule de semaine est indisponible.

**Endpoints non câblés** : `/score`, `/score/week` et les alertes continuent d'appeler le sommet seul. Un appel de zone pèse 27,9 sur le quota Open-Meteo (9 points × 31 variables) contre 3,1 pour le sommet seul, sans effet sur le score avant la 11.4. Le câblage est donc laissé à la 11.4.

**Le cas du 6/12 (Moucherotte, 12 h)** : le score ne change pas (**0 / `none`**, `cloud_base` null, `clear_sky`), la formule ne lisant que le sommet. En revanche la donnée existe désormais : la maille de vallée à 213 m a `cloud_base` = 294 m (1000 hPa saturé ; 975 et 950 hPa saturés aussi), `cloud_cover_low` = 100 %, `pressure_msl` = 1036,8 hPa, alors que le sommet à 1862 m ne garde que les niveaux 800 et 700 hPa (les autres sont sous le sol). La table d'or V0 (687 cas) passe sans modification.

Détail, quota et sources : `backend/docs/story-11-3-profil-vallee.md`.

---

## Changements de la story 11.4 (non livrée)

Changement de formule validé (D1 à D7 du [plan](../fiabilite-meteo/plan.md)) : le score ne lit plus le profil du sommet mais celui de la **vallée**, et un verdict `high` exige que le sommet **émerge** de la couche. Spécification complète : `backend/docs/story-11-4-emergence-sommet.md`.

**Ce qui change** : `/score`, `/score/week` et les alertes favoris lisent la zone (sommet + vallée) ; la couche basse vient de `app/domain/cloud_layer.py` (niveaux saturés `RH >= 88 %` et `T − Td < 2 °C`, 8 niveaux de 1000 à 700 hPa, brouillard au sol si `T − Td < 1`, `RH > 95 %`, vent < 10 km/h) ; la composante « base des nuages » se lit sur le **haut** de la couche ; humidité, vent et `pressure_msl` sont ceux de la vallée ; barrière n°2 (`cloud_cover_low < 45 %`) lue en vallée ; barrière n°1 = pas de couche, couche ouverte vers le haut ou haut ≥ sommet. Poids, seuils et 4 plafonds identiques, avec en plus l'indicateur de vallée `T(850 hPa) − T(2 m vallée)` : > 3 °C renforce l'inversion, ≤ 0 plafonne à 39. Un 5e plafond, ajouté à la revue (D1) : sommet pris dans le nuage (nuages bas du sommet ≥ 30 %) → 39 ; il couvre aussi le sommet isolé qui est sa propre vallée et baigne dans le brouillard. Effet nul sur les 120 heures de recette. Verdict `high` : score ≥ 70, inversion, **le sommet émerge** (haut de couche ≤ sommet − 150 m ET nuages bas du sommet < 30 %), couverture de vallée ≥ 55 %.

### Pipeline V1

```mermaid
flowchart TD
    A["Open-Meteo : 1 appel pour la zone, sommet et 8 points à 8 km"] --> B["Service : vallée = maille la plus basse, mémorisée 30 jours, ensuite 2 points seulement"]
    B --> C["cloud_layer : couche de la vallée sur 8 niveaux, base et haut, ou brouillard au sol, ou aucune"]
    C --> D{"Barrière 2 : cloud_cover_low de la vallée inférieur à 45 pour cent ?"}
    D -->|"oui"| Z2["score 0, verdict none, code clear_sky"]
    D -->|"non"| E{"Barrière 1 : pas de couche, couche ouverte, ou haut de couche supérieur ou égal au sommet ?"}
    E -->|"oui"| Z["score 0, verdict none, code overcast_summit"]
    E -->|"non"| F["5 composantes lues en vallée : haut de couche 0.35, humidité 0.20, inversion 0.20, vent 0.15, pression msl 0.10"]
    F --> G["indicateur de vallée T850 moins T2m : plus de 3 renforce l'inversion, 0 ou moins plafonne à 39"]
    G --> H["5 caps : pas d'inversion 39, haut de couche proche 55, couverture sous 55 pour cent 55, vent 20 km/h ou plus 39, sommet dans le nuage 39"]
    H --> I{"Verdict"}
    I -->|"70 ou plus, inversion, sommet émerge, couverture 55 ou plus"| V1["high : summit_emerges avec layer_top_m et margin_m"]
    I -->|"40 ou plus"| V2["medium"]
    I -->|"moins de 40"| V3["low"]
```

### Coupe verticale V1 le 6/12 à 12 h

```mermaid
flowchart TB
    subgraph SOMMET["Sommet : 1901 m, vérifie seulement l'émergence"]
        S1["Nuages bas du sommet : 0 pour cent, inférieur à 30 : le sommet est dégagé"]
    end
    subgraph VALLEE["Vallée : maille de 213 m, source de la couche"]
        V1["Au-dessus de 925 m : niveau 925 hPa non saturé, haut de couche"]
        V2["Couche saturée : 1000, 975 et 950 hPa, base 294 m, couverture basse 100 pour cent"]
        V3["Sol de la vallée : 213 m"]
        V1 --> V2 --> V3
    end
    SOMMET -- "marge d'émergence : 1901 moins 925 = 976 m, au moins 150 m exigés" --> VALLEE
```

### Exemple chiffré du 6/12 à 12 h, rejoué en V1

Vallée à 213 m : HR 89 %, vent 2,1 km/h, `pressure_msl` 1036,8 hPa, nuages bas 100 % (sommet 0 %). Niveaux saturés 1000, 975 et 950 hPa (294 à 708 m) ; 925 hPa (925 m) ne l'est plus : base 294 m, **haut de couche 925 m**. Composantes : base 1,0 ; humidité 0,829 ; vent 1,0 ; inversion 0,925 (delta 4,4 °C) ; pression 1,0. Score brut 0,35 + 0,166 + 0,15 + 0,185 + 0,10 = 0,951. Indicateur de vallée : T850 5,1 − T2m 4,8 = 0,3 °C (ni renfort ni plafond). Le sommet émerge (925 ≤ 1901 − 150, marge 976 m). Résultat : **95 / `high`**, code `score.context.high.summit_emerges` avec `layer_top_m` 925 et `margin_m` 976. En V0 : 0 / `none`.

### Recette sur relevés réels (Moucherotte, sommet 1901 m)

| Cas | Score | Verdict | Code | Haut de couche | Marge |
|-----|-------|---------|------|----------------|-------|
| 6/12 9 h | 95 | high | `high.summit_emerges` | 925 m | 976 m |
| **6/12 12 h** | **95** | **high** | `high.summit_emerges` | 925 m | 976 m |
| 6/12 15 h | 92 | high | `high.summit_emerges` | 919 m | 982 m |
| 26/11 9 h et 12 h | 0 | none | `none.overcast_summit` (couche ouverte) | — | — |
| 29/11 12 h | 0 | none | `none.clear_sky` | — | — |
| 28/11 9 h | 39 | low | `low.no_inversion` (D7 bloque un faux `high` à environ 82) | 839 m | — |
| 28/11 12 h | 0 | none | `none.clear_sky` | — | — |
| 05/12 12 h | 0 | none | `none.overcast_summit` | — | — |
| 05/12 20 h | 92 | high | `high.summit_emerges` | 901 m | 1000 m |

Écart connu : le 05/12 à 12 h, le plan attendait « brouillard au sol, au plus `medium` ». Les relevés ne remplissent pas la règle du brouillard (nuages bas de vallée 61 %, aucun niveau saturé, `T − Td` = 2,29 °C, HR 85 %) ; la formule rend `none.overcast_summit` sans seuil inventé. Le brouillard est couvert par des tests synthétiques.

**Contrat de réponse** (cassé sans compatibilité, D2) : codes `high.summit_emerges` et `medium.ground_fog` ajoutés ; `high.stable_window` et `high.favorable_window` retirés ; `conditions` gagne `layer_top_m` et `valley_inversion_c` ; `cloud_base_gap_m` se mesure au haut de couche. `cloud_layer_viz` est rempli depuis la vallée ; `predictions.cloud_base` garde la **base** de la couche de vallée (peut être `null`), sans migration.

**Quota Open-Meteo** (31 variables par point) : premier appel ou vallée inconnue = 9 points, poids ≈ 27,9 ; vallée mémorisée (30 jours) = 2 points, ≈ 6,2 ; vallée = sommet = 1 point, ≈ 3,1. Cache `weather:v2:valley:{lat}:{lng}`.

**Table d'or V0** : 0 cas sur 687 modifié, rejouée par la composition `_score_from_layer` ; les changements délibérés sont couverts par `TestCalculateScoreV1` et la recette.

**Reste ouvert** : mobile (story 11.2 : nouveaux codes, affichage), validation sur davantage de jours, brouillard jamais `high`, divergence du 05/12 à 12 h.

---

## Historique par version

Règle : **chaque story 11.1 à 11.4 ajoute sa ligne** (et toute story future qui change la formule, ses entrées ou ses sorties), avec le changement de formule et l'effet rejoué sur le 6/12/2026 à 12 h au Moucherotte.

| Version backend | Date | Changement de formule | Effet sur le cas du 6/12 (12 h, Moucherotte) |
|---|---|---|---|
| V0 / 1.2.0 (en production) | 2026-12-06 (état documenté le 2026-12-07) | Référence : un seul point au sommet, `cloud_base` par Skew-T sur 925/850/800/700 hPa avec sentinelle 5000, deux barrières (base ≥ sommet, couverture basse < 45 %), 5 composantes, 4 plafonds. | **0 / `none`**, `cloud_base` 5000, barrière n°1 ; soleil affiché. Attendu : `high`, environ 95. |
| 1.3.0 — 11.1 (non livrée) | branche `feature/11-1-plus-de-faux-zero` | Plus de sentinelle 5000 (`cloud_base` nullable), plus de valeur par défaut (cellule indisponible / 503), codes `none.clear_sky` et `none.overcast_summit`, clés Redis `v2`, `predictions.cloud_base` nullable. Poids, seuils, plafonds inchangés. | Toujours **0 / `none`**, mais `cloud_base` null et code `clear_sky`. Correction réelle en 11.3 / 11.4. |
| 1.3.0 — 11.3 (non livrée) | branche `feature/11-3-profil-vallee` | Aucun changement de formule. Données : 8 niveaux, `pressure_msl`, `cloud_cover`, niveaux sous le sol écartés, appel de zone (sommet + 8 points à 8 km), vallée = maille la plus basse, cache `weather:v2:area:*`. Endpoints non câblés. | Toujours **0 / `none`** au sommet ; la vallée (213 m) porte `cloud_base` 294 m et `cloud_cover_low` 100 %, prêts pour la 11.4. Table d'or V0 inchangée. |
| 1.3.0 — 11.4 (non livrée) | branche `feature/11-4-emergence-sommet` | Formule V1 : couche lue en vallée (8 niveaux, haut de couche, brouillard au sol), émergence du sommet (haut ≤ sommet − 150 m et nuages bas du sommet < 30 %), humidité / vent / `pressure_msl` en vallée, indicateur d'inversion de vallée T850 − T2m (> 3 renforce, ≤ 0 plafonne à 39). Zone câblée sur `/score`, `/score/week` et les alertes ; vallée mémorisée 30 jours (appels à 2 points). Contrat cassé (D2) : `high.summit_emerges`, `medium.ground_fog`. Poids et seuils inchangés ; 5e plafond « sommet dans le nuage » (39). | **95 / `high`**, haut de couche 925 m, marge d'émergence 976 m. Recette : 9 h 95, 15 h 92, 26/11 et 05/12 12 h `none.overcast_summit`, 28/11 9 h `low` (faux positif bloqué par D7). |
| 1.3.0 (Epic 11, suite) | prévue, non livrée | Mobile 11.2 (nouveaux codes, affichage) livré avec la 11.4 ; validation sur davantage de jours. | À rejouer et à renseigner dans chaque PR. |

---

## Écarts entre docs et code

Le code fait foi. Écarts constatés :

1. **Durée de vie du cache météo.** `CLAUDE.md` (racine) annonce « cache Redis (TTL 10 min) » (schéma d'architecture et règle « Deux caches distincts »). Le code est à **1 800 s = 30 min** (`backend/app/services/weather.py:23`) ; `backend/docs/score-algorithm.md` dit déjà 30 min. Corrigé dans `CLAUDE.md` lors de la story 11.4.
2. **Référence `score.py:185` du plan (cause 1).** Le fichier du domaine `backend/app/domain/score.py` fait 165 lignes. La ligne 185 qui fixe le point de mesure est dans **`backend/app/api/v1/endpoints/score.py`** (appel à `weather_service.get_forecast`), et `:288` pour `/score/week`.
3. **Docstring de `score.py` : « 4 composantes ».** Les lignes 11 et 98 parlent de 4 composantes, alors que le code en calcule et en pondère **5** (base, humidité, vent, inversion, pression). `docs/contexte/score.md` est juste (5).
4. **Docstring de `open_meteo.py:11` et `score.py:5-6`.** Elles décrivent 5000 comme « ciel clair » et la barrière n°1 comme « nuages au niveau ou au-dessus du sommet ». En code, 5000 veut seulement dire « aucune détection » : le détecteur ne distingue pas un ciel clair, une couche réellement haute et un profil enterré. C'est la cause 4 du plan.
5. **`weather_types.py` : « 925 hPa ≈ 800 m, 850 hPa ≈ 1500 m ».** Ce sont des ordres de grandeur standards ; à 12 h le 6/12 les altitudes renvoyées sont 915 m (915,98 tronqué) et 1 606 m (et, au Moucherotte, sous le relief).
6. **Ligne soleil de `ScoreCard.tsx:81`.** Le plan et l'audit présentent cette ligne comme la logique du soleil. Elle ne choisit que le libellé de secours « Dégagé » ; le dessin de soleil est piloté par `hideCloudInViz` (`:82`, `:165`) pour tout verdict `none`, et le libellé affiché est celui de `label_code` (« Pas de nuages »). Les conclusions du plan restent justes : un `none` affiche toujours le soleil.
7. **Recoupement des anciennes docs.** `backend/docs/score-algorithm.md` : pondérations, seuils 45 / 55, caps, `PRESSURE_LEVELS` et TTL 30 min concordent avec le code. `backend/docs/story-3-1-pipeline-score.md` ne contient pas de valeur contredite sur les points vérifiés (clé de cache avec l'heure). Je n'ai pas relu ligne à ligne les tableaux d'exemples chiffrés de `score-algorithm.md`.

## Points incertains

- Le rejeu utilise le relevé de 12 h 41 (nouvel appel après l'incident), pas la réponse brute reçue par la production à 11 h 53, qui reste inconnue (audit). Les neuf scores de production et du rejeu concordent.
- La « vraie » couche du 6/12 (environ 707-925 m selon l'audit, ou 294 m pour le premier niveau saturé) est une estimation du modèle, cohérente avec la webcam du Vertige des Cimes mais pas mesurée au point du sommet.
- Le comportement exact de `best_match` d'Open-Meteo (quel modèle sert chaque maille) n'est pas documenté dans le repo ; l'audit montre que Météo-France AROME et la sélection automatique peuvent différer.

## Changements de la story 11.5 (non livrée)

Aucun changement de formule : la 11.5 ajoute le **banc de recette** (`backend/scripts/replay_score.py`, détail dans `backend/docs/story-11-5-banc-recette.md`). Il rejoue des relevés Open-Meteo enregistrés heure par heure, sans réseau, par la chaîne de l'API (provider, choix de vallée, `calculate_score`), et compare trois méthodes : la V0 (copie figée dans `scripts/replay/v0.py`), la V1 et un repère simple « nuages bas de la vallée >= 55 % ET nuages bas du sommet < 30 % ».

```mermaid
flowchart LR
    R["Relevé Open-Meteo enregistré : sommet + 8 points"] --> P["OpenMeteoProvider + choix de la vallée"]
    R --> S["Point du sommet seul"]
    P --> V1["V1 : calculate_score"]
    P --> REF["Repère : vallée >= 55 pour cent et sommet < 30 pour cent"]
    S --> V0["V0 figée"]
    V0 --> M["Alerte = verdict high (réglable)"]
    V1 --> M
    REF --> M
    C["Cas observés étiquetés par Alex"] --> M
    M --> O["Mers ratées, fausses alertes, incertains, effectifs par bassin et horizon"]
```

**Résultats sur le Moucherotte (14 jours, 70 heures, `best_match`)** : V0 0 alerte, V1 6 alertes (5/12 18 h, 6/12 à 6, 9, 12, 15, 18 h), repère 11 alertes. Sans étiquettes, ce sont des accords entre méthodes, pas des taux de justesse.

**`meteofrance_seamless` (D6)** : le modèle renvoie `null` pour tout le niveau 975 hPa. Avec le provider actuel, les 70 heures seraient indisponibles ; sans ce niveau, 70/70 heures, 4 alertes, écart moyen de 6,9 points avec `best_match`. La production reste sur `best_match`.

**À faire par Alex** : étiqueter les cas (`scripts/replay/cases.json`), fixer le taux de mers ratées acceptable.

