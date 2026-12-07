# Algorithme de score

> Explication détaillée, diagrammes, exemple chiffré du 6/12/2026 et historique par version : [`score-fonctionnement.md`](score-fonctionnement.md).

Sorti de `CLAUDE.md` pour alléger le contexte chargé à chaque session. Ce fichier fait autorité sur son sujet.

### Algorithme de score (`backend/app/domain/`)

**`cloud_base`** : calculé par méthode Skew-T à partir de température et point de rosée (pas un champ Open-Meteo direct).

Conditions bloquantes (verdict `"none"`, score 0) :
1. `cloud_base >= peak_altitude` (mer de nuage physiquement impossible)
2. `cloud_cover_low < 45 %` (couche basse trop fragmentée)

Score brut (si aucune condition bloquante) :

```python
score = (
    0.35 * cloud_base_score   # nuages bien sous le sommet
  + 0.20 * inversion_score    # T(850hPa) - T(925hPa)
  + 0.20 * humidity_score
  + 0.15 * wind_score         # vent faible = nuages stables
  + 0.10 * pressure_score     # anticyclone
)
```

Caps (`_apply_score_caps` dans `app/domain/score_components.py`), appliqués après le score brut :

| Condition | Cap absolu | Facteur |
|-----------|------------|---------|
| Pas d'inversion (T850 ≤ T925) | 39 | ×0.55 |
| `cloud_base` > sommet − 150 m | 55 | ×0.78 |
| `cloud_cover_low` < 55 % | 55 | ×0.82 |
| Vent ≥ 20 km/h | 39 | ×0.60 |

Final = `min(cap_absolu, round(score_brut × facteur))` pour chaque cap actif.

Verdict `"high"` : **toutes** ces conditions — `final_score >= 70`, inversion (`T850 > T925`), `cloud_base <= sommet − 150 m`, `cloud_cover_low >= 55 %`. Sinon `final_score >= 70` tombe en `"medium"`. Seuils : `"medium"` 40–69, `"low"` < 40.

Toute modification de la formule ou des seuils = changement métier : demander confirmation avant de coder, et couvrir chaque cas limite dans `tests/test_score*.py`.
