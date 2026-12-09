# Diagnostic V1 du score (backend develop @317ff88)

Repo intact, sans git. Les 3 appels Open-Meteo sont faits (17:25:13, 17:26:40, 17:28:07), aucun depuis. Ma copie de la V1 reproduit `calculate_score` à l'identique sur les 43 midis.

## 1. Constat chiffré

Résultats en high / high+medium. FA = fausse alerte.

| Classe | V1 | V0 | Repère R0 |
|---|---|---|---|
| Continue (8) | 1/1 | 0/0 | 1 |
| Partielle (7) | 0/0 | 0/0 | 1 |
| Absente (17), FA | 0/1 | 0/0 | 1 |
| Bouchée (11), FA | 0/0 | 0/0 | 0 |

Mers continues : 4 none, 3 low, 1 high. La V1 en rate 7 sur 8 : le fondateur a raison.

## 2. Histogramme des causes

Portes (none) : G1 ciel clair sur la maille la plus basse, G2 rien de saturé, G3 couche non bornée, G4 haut au-dessus du sommet.

| Échantillon | G1 | G3 | G4 | G2 | high | Plafonds low/medium |
|---|---|---|---|---|---|---|
| 43 midis | 23 | 7 | 3 | 4 | 1 | sommet (D1) 4, pas d'inversion 3, D4 1, vent 1 |
| 8 continues | 4 | 0 | 0 | 0 | 1 | inversion + sommet 2, D1 seul 1 |
| 175 h prévues | 42 | 59 | 29 | 8 | 15 | pas d'inversion 12 (D7 seul 5), sommet 11 |
| 30 j Moucherotte + Revard (300) | 157 | 62 | 21 | 10 | 13 | pas d'inversion 26, sommet 17 |

**Le 5/12** (une couche est relevée par les METAR à LFLS et LFLB) :
- **Moucherotte**, « partielle » à midi. Causes : H3 + H2.
  - 6 h et 9 h : G1. La maille de 213 m est à 0 % alors que celles de 228 m et 1084 m sont à 83–100 %.
  - 12 h : G2, pas G1. La vallée est à 61 % mais l'HR plafonne à 85 % à 950 hPa (seuil 88).
  - 15 h : G1, les mailles basses ne dépassent pas 53 %.
- **Revard**, « continue ».
  - 12 h et 18 h : G1 sur la maille du lac (32 %, puis 0 %), alors que les trois autres mailles basses sont à 75–100 %.
  - 15 h : low 39, à cause de D7.

## 3. Hypothèses

- **H1 confirmée : le sommet est lu sur une maille trop basse.**
  - Hauteur de maille face à l'altitude réelle : Moucherotte 1412 m pour 1901 m, Revard 1382 m pour 1506 m, Chamechaude 1449 m pour 2082 m, Reculet 1379 m pour 1717 m.
  - `cloud_cover_low` n'est pas corrigé (720/720 identiques), seule T2m l'est.
  - Le 12/06 au Revard : sommet noté 42 % (visibilité 240 m), alors que le belvédère dominait la mer.
- **H2 surtout infirmée.** HR à 89–100 % quand le modèle a la couche. Exceptions : le 5/12 (85 %) et le 11/07 au Moucherotte, saturé seulement à 875 hPa (absent de la prod).
- **H3 confirmée, première cause corrigeable.** 3 mers continues sur 8, et le 5/12, tombent en G1 alors que 2 ou 3 mailles du même bassin sont à 66–100 %.
- **H4 structurelle.** Le trou de 450 m entre 900 et 850 hPa, avec un haut de couche pris au niveau suivant, le place à 1500–1600 m. D'où les G4 au Revard et à Tournerond. Seul, aucun gain sur les midis.
- **H5 : D7 est fragile.**
  - T850−T2m en vallée sur les 8 mers continues : −8,4, −2,8, −8,3, −2,6, −4,4, −0,8, +0,3, +0,2.
  - Sous un stratus, la couche brassée donne un gradient négatif malgré 4,4–4,7 °C d'inversion au sommet.
  - 8/12 à 12 h, Moucherotte : D7 seul donne low 39 (couche saturée, sommet à 0 %).
- **Autres constats.**
  - Modèle aveugle certains jours (11/14 au Revard : anneau à 0–11 %).
  - Baisser le seuil d'HR fait monter le haut de couche : le 5/12 au Revard, high devient none.
  - 8 positifs seulement : risque de surapprentissage.

## 4. Corrections classées par gain mesuré

Comptes en high ; FA sur les 28 midis sans mer.

| Variante | Continues | Partielles | FA | 175 h high | Effort | Risque FA |
|---|---|---|---|---|---|---|
| C3 = C2 + 875 hPa + HR 85 + haut médian | 4/8 | 2/7 | 0 | 27 | moyen | moyen |
| C2 = vallée multi-mailles + sans D7 + sommet par profil | 4/8 | 1/7 | 0 | 25 | faible | faible |
| R2 : ≥ 2 mailles basses ≥ 55 % et sommet < 30 % | 4/8 | 1/7 | 0 | 26 | faible | faible |
| CF8 : maille basse la plus couverte | 2/8 | 1/7 | 0 | 20 | faible | faible |
| CF6 : sans D7 | 1/8 (+1 en combinaison) | 0 | 0 | 19 | trivial | faible |
| C4 : aucune inversion exigée | 5/8 | 1/7 | 0 | 27 (42 alertes) | faible | élevé |

Plafond du modèle seul : 4 ou 5 mers sur 8. Le reste vient de jours où il ne voit pas la couche.

## 5. Epic 12 « score fiable »

1. **Banc de vérité** : webcams et METAR annotés dans `replay_score cases`, taux de détection et de fausses alertes, règles figées avant une mesure prospective.
2. **Vallée multi-mailles**, avec une garde de contraste.
3. **Retrait de D7**, en gardant l'inversion de couche.
4. **Sommet jugé sur l'HR du profil**, interpolée à l'altitude réelle.
5. **Niveau 875 hPa** et haut de couche interpolé.
6. **Jours où le modèle ne voit pas la couche** : signal d'observation (METAR, écart d'ensoleillement ICON-CH2, qui détectait le 5/12) et verdict « incertain ».
7. **Validation métier** par Alex, et cas limites dans `tests/test_score*.py`.

## Fichiers

Dossier : `/private/tmp/claude-501/s/588760693778/scratchpad/epic12/diagnostic/`.

| Rôle | Fichiers |
|---|---|
| V1 paramétrable | `diaglib.py` |
| Scripts | `step1`–`step4_*.py`, `capture_*.py` |
| Tables | `midis_v1.csv`, `details_midis.txt`, `portes.txt`, `contrefactuels.txt`, `forecast_175h_detail.txt` |
| Données | `data/` |
| Ce rapport | `rapport.md` |

Lancement depuis `backend/` (venv activé) : `PYTHONPATH=.:scripts python <script>`.
