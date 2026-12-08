# Algorithme de score

> Explication détaillée, diagrammes, exemples chiffrés du 6/12/2026 et historique par version : [`score-fonctionnement.md`](score-fonctionnement.md). Spécification de la story : `backend/docs/story-11-4-emergence-sommet.md`.

Sorti de `CLAUDE.md` pour alléger le contexte chargé à chaque session. Ce fichier fait autorité sur son sujet.

### Algorithme de score V1 (`backend/app/domain/`, story 11.4)

Le score se calcule sur une **zone** : le sommet et un anneau de 8 points à 8 km, lus en un seul appel Open-Meteo (`get_forecast_area`). La maille la plus basse de la zone est la **vallée** (`valley_profile.py`). Le sommet ne sert plus qu'à vérifier que la couche est sous lui (nuages bas du sommet) ; la couche, l'humidité, le vent, la pression et l'inversion se lisent **en vallée**.

**Couche basse** (`app/domain/cloud_layer.py`, fonctions pures). Niveaux lus : 1000, 975, 950, 925, 900, 850, 800, 700 hPa (les niveaux sous le sol de la maille + 50 m sont écartés). Un niveau est saturé si `HR >= 88 %` et `T − Td < 2 °C`.

| Type | Condition | Base / haut de couche |
|------|-----------|-----------------------|
| `levels` | un tronçon de niveaux saturés | base = 1er niveau saturé ; haut = altitude du 1er niveau non saturé au-dessus |
| `unbounded` | saturé jusqu'au dernier niveau lu | haut inconnu : le sommet est dans les nuages |
| `ground_fog` | aucun niveau saturé, `T2m − Td2m < 1 °C`, `HR > 95 %`, vent < 10 km/h | épaisseur inconnue : jamais `high` |
| aucune | le reste (dont brouillard avec vent ≥ 10 km/h) | |

**Émergence** (D4) : le sommet émerge si le haut de couche est connu, `<= sommet − 150 m` et si les nuages bas du sommet sont `< 30 %`.

Conditions bloquantes (verdict `"none"`, score 0) :
1. `cloud_cover_low` de la **vallée** `< 45 %` → `none.clear_sky`
2. pas de couche, couche `unbounded`, ou haut de couche `>= sommet` → `none.overcast_summit`

Score brut (si aucune condition bloquante), poids inchangés :

```python
score = (
    0.35 * cloud_base_score   # haut de la couche de vallée sous le sommet (200 m / 500 m)
  + 0.20 * inversion_score    # T(niveau au-dessus de la couche) - T(dernier niveau saturé)
  + 0.20 * humidity_score     # HR 2 m de la vallée
  + 0.15 * wind_score         # vent 10 m de la vallée
  + 0.10 * pressure_score     # pressure_msl de la vallée
)
```

Indicateur d'inversion de vallée (D7) : `T(850 hPa) − T(2 m en vallée)`. Au-dessus de 3 °C, il renforce la composante inversion (maximum des deux). À 0 °C ou moins, il compte comme « pas d'inversion » (cap n°1).

Caps (`_apply_score_caps` dans `app/domain/score_components.py`), appliqués après le score brut :

| Condition | Cap absolu | Facteur |
|-----------|------------|---------|
| Pas d'inversion au-dessus de la couche, ou indicateur de vallée ≤ 0 °C | 39 | ×0.55 |
| Haut de couche > sommet − 150 m | 55 | ×0.78 |
| `cloud_cover_low` de la vallée < 55 % | 55 | ×0.82 |
| Vent de vallée ≥ 20 km/h | 39 | ×0.60 |
| Sommet pris dans le nuage : nuages bas au sommet ≥ 30 % (D1) | 39 | — |

Final = `min(cap_absolu, round(score_brut × facteur))` pour chaque cap actif.

Verdict `"high"` : **toutes** ces conditions — `final_score >= 70`, inversion présente (au-dessus de la couche et en vallée), le sommet émerge, `cloud_cover_low` de la vallée `>= 55 %`. Sinon `final_score >= 70` tombe en `"medium"`. Seuils : `"medium"` 40–69, `"low"` < 40.

Codes de contexte nouveaux : `score.context.high.summit_emerges` (`layer_top_m`, `margin_m`), `score.context.medium.ground_fog`. Retirés : `high.stable_window`, `high.favorable_window`. `conditions` gagne `layer_top_m` et `valley_inversion_c`.

Quota Open-Meteo : premier appel (vallée inconnue) = zone de 9 points, poids ≈ 27,9 ; ensuite la vallée est mémorisée 30 jours (`weather:v2:valley:{lat}:{lng}`) et chaque appel interroge 2 points, poids ≈ 6,2.

Toute modification de la formule ou des seuils = changement métier : demander confirmation avant de coder, et couvrir chaque cas limite dans `tests/test_score*.py`. La table d'or V0 (687 cas) rejoue la composition `_score_from_layer` : elle ne doit pas changer sans justification écrite.
