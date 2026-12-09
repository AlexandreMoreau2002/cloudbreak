# Fiabilité du score : constat et proposition Epic 12 / 13 (2026-12-08)

Étude faite par cinq agents (diagnostic, vérité terrain, signaux Open-Meteo, état de l'art,
webcams). Rien n'est codé, aucune formule n'est modifiée. Les scripts et tables sont dans ce dossier.

## 1. Ce qu'on a mesuré

**Vérité terrain automatique** : pour chaque bassin, METAR de l'aéroport de vallée (couche
BKN/OVC sous le sommet) + humidité d'une station d'altitude (≤ 85 % = au-dessus de la couche).
Contrôlée contre les 41 midis étiquetés à la webcam : précision 75 %, rappel 75 %. C'est un
instrument imparfait mais utilisable (sans le test d'humidité, la précision tombe à 47 %).

Échantillon : 5 bassins (Grenoble/Moucherotte, Chambéry/Revard, Annecy/Crêt de Châtillon,
Genève/La Dôle, Clermont/Puy de Dôme) × 30 jours (8/11 → 7/12) × 9 h, 12 h, 15 h = 450 créneaux,
dont **82 avec une mer**.

| Méthode | Mers détectées | Fausses alertes | Précision |
|---------|---------------|-----------------|-----------|
| V0 (en production) | **0 / 82** | 0 | — |
| V1 (Epic 11, sur `develop`), verdict `high` | **32 / 82 (39 %)** | 5 | 86 % |
| Repère simple (nuages bas vallée ≥ 55 % et sommet < 30 %) | 56 % | — | 67 % |

V1 par bassin : Grenoble 3/21, Chambéry 3/14, Annecy 8/10, Genève 13/23, Clermont 5/14.

**Fréquence réelle** : sur 30 jours, au moins un créneau avec mer 10 jours à Grenoble, 10 à
Genève, 7 à Chambéry, 6 à Clermont, 4 à Annecy. Du 1er au 7 décembre : 7 jours sur 7 à Genève,
3 à 4 ailleurs ; les 5, 6 et 7 décembre, mer dans les cinq bassins. **L'impression « il y en a
tous les jours et l'app dit le contraire » est juste** : la production (V0) n'en voit aucune.

## 2. Pourquoi la V1 rate encore 6 mers sur 10

Sur les 8 mers continues vues à la webcam (2 au Moucherotte, 6 au Revard) : V1 donne 1 `high`, 3 `low`,
4 `none`. Causes, par ordre de poids :

1. **La vallée = la maille la plus basse de l'anneau.** C'est souvent la maille d'un lac ou d'un
   fond de vallée où le modèle met 0 % de nuages bas alors que les autres mailles sont à 66-100 %.
   Première cause corrigeable : sur 30 jours, 157 heures sur 300 s'arrêtent là (« ciel clair en
   vallée »).
2. **Les nuages du sommet sont lus sur une maille plus basse que le sommet**, sans correction :
   Moucherotte lu à 1412 m (réel 1901), Chamechaude 1449 (2082), Reculet 1379 (1717), Revard 1382
   (1506). Le « sommet » est en fait dans la couche.
3. **Le plafond D7 (pas d'inversion de vallée ⇒ `low 39` maximum)** est trop strict : sous un
   stratus l'air est brassé et T850 − T2m est négatif sur 6 des 8 mers.
4. **Il manque le niveau 875 hPa** : 450 m sans mesure entre 900 et 850 hPa ; certaines couches
   n'y sont saturées que là.
5. **Limite du modèle** : même en corrigeant 1 à 4, le modèle seul détecte 4 à 5 mers sur 8.
   Les autres jours, il ne voit pas la couche (biais connu : les modèles dissipent les stratus
   trop tôt et sous-estiment les lacs d'air froid).

Contrefactuels testés, sans fausse alerte ajoutée sur l'échantillon webcam :

| Variante | Contenu | Mers continues détectées |
|----------|---------|--------------------------|
| V1 actuelle | — | 1 / 8 |
| C2 | vallée multi-mailles, sans D7, sommet jugé sur le profil à sa vraie altitude | 4 / 8 |
| C3 | C2 + 875 hPa + seuil HR 85 % + haut de couche interpolé | 4 / 8 (+2 partielles) |
| C4 | aucune inversion exigée | 5 / 8, mais risque de fausses alertes élevé |

## 3. Ce qui peut combler le reste

- **Un second modèle** : ICON-CH2 (MeteoSwiss, 2 km, ~5 jours, `meteoswiss_icon_ch2`). Le
  meilleur signal trouvé est l'écart de durée d'ensoleillement sommet − vallée ; il détecte le
  5/12, que `best_match` (= ICON-D2 ici) rate. Couverture à vérifier hors Alpes et Jura
  (Massif central, Pyrénées).
- **L'observation du jour** (METAR, stations d'altitude) pour J0 : c'est la source la plus sûre
  pour « est-ce qu'il y a une mer maintenant », et la persistance (mer hier ⇒ mer probable
  aujourd'hui) est l'une des méthodes les plus efficaces citées dans la littérature.
- **Un ensemble** : seul ICON-D2-EPS (20 membres, 2 jours) résout les vallées ; il donne une vraie
  probabilité à J0-J+2.
- **Au-delà de J+2** : aucun modèle ne résout les vallées. On peut annoncer un régime
  (anticyclone, inversion probable), pas une mer sur un sommet précis.
- À écarter : `cloud_cover_{niveau}hPa` (déduit de l'HR), `boundary_layer_height`,
  `visibility`, AROME HD (pas d'ensoleillement), IFS.

**Les 8 mers continues, une par une** (12 h ; « obs. » = METAR + station d'altitude du jour ;
C2 et C4 : variantes du tableau ci-dessus) :

| Date | Sommet | V1 | C2 | C4 | Obs. du jour | Veille (webcam) |
|------|--------|----|----|----|--------------|-----------------|
| 07/11 | Moucherotte | none | none | none | hors fenêtre | inconnue |
| 06/12 | Moucherotte | high | high | high | oui | partielle |
| 14/11 | Revard | none | none | none | oui | vue bouchée |
| 27/11 | Revard | low | low | medium | non à 12 h, oui à 15 h | vue bouchée |
| 28/11 | Revard | none | high | high | non | mer |
| 01/12 | Revard | low | low | high | oui | absente |
| 05/12 | Revard | none | high | high | oui | absente |
| 06/12 | Revard | low | high | high | oui | mer |

Corrections du modèle (C2) : 4/8. Corrections + observation du jour : 6/8, 7/8 en comptant le
27/11 à 15 h. Le 14/11 et le 7/11, le modèle n'a aucune couche saturée (HR maximale 75 % et 89 %) :
aucune formule ne peut les prévoir, seule une observation les voit. 8/8 n'est donc atteignable
qu'à J0, par les observations (dont la webcam en direct) ; en prévision, le plafond mesuré est
5 à 6 sur 8.

Personne ne publie d'algorithme de prévision de mer de nuages : MeteoSwiss la fait faire par des
prévisionnistes. « Fiable partout » n'est atteignable qu'en combinant modèle corrigé, second
modèle et observations, et en étant honnête sur l'horizon.

## 4. Proposition Epic 12 « Score fiable » (condition de la prochaine MEP)

| Story | Contenu | Formule ? |
|-------|---------|-----------|
| 12.0 | **Banc de vérité automatique** : `truth.py` (METAR IEM + Météo-France horaire + MeteoSwiss), cas auto-étiquetés, métriques rappel / précision par bassin, semaines tenues à l'écart pour la recette, intégration des étiquettes webcam | non (outillage) |
| 12.1 | Vallée multi-mailles (au moins 2 mailles basses couvertes) | oui |
| 12.2 | Sommet lu à sa vraie altitude (profil HR interpolé) + niveau 875 hPa + haut de couche interpolé | oui |
| 12.3 | Plafond D7 revu : l'inversion jugée au sommet de la couche, plus T850 − T2m | oui |
| 12.4 | Second modèle ICON-CH2 et consensus entre modèles ; mesure du quota Open-Meteo | oui |
| 12.5 | Observation du jour (METAR / station d'altitude) et persistance pour J0 ; source de production à valider | oui |
| 12.6 | Affichage selon l'horizon : score complet J0-J+2, tendance au-delà (backend + mobile) | contrat |
| 12.7 | Recette sur semaines tenues à l'écart, puis MEP backend + release mobile ensemble | — |

**Porte de MEP proposée** : précision ≥ 85 % (ne jamais faire monter quelqu'un pour rien) et
rappel ≥ 70 % à J0-J+1, mesurés sur des semaines que la mise au point n'a pas vues, sur au moins
trois bassins. Si la porte n'est pas atteinte, pas de MEP.

Conséquence : la MEP de l'Epic 11 seule est suspendue. Ne pas soumettre de build mobile tiré de
`develop` avant la fin de l'Epic 12 : 12.6 change encore le contrat, ce serait deux releases.

## 5. Epic 13 « Affinage par la boucle de retour »

- Boucle webcam automatisée et élargie (section 6).
- Probabilité J0-J+2 par ICON-D2-EPS et calibration (score de Brier).
- Retour terrain dans l'app (« j'y suis : mer / pas de mer »).
- Post-traitement statistique, puis apprentissage quand il y aura assez de cas.
- Règles ou seuils par bassin.
- Nowcasting satellite (EUMETSAT, inscription requise).

## 6. Boucle de vérification bi-hebdomadaire (en parallèle du code)

- **Quand** : lundi et jeudi, vers 13 h.
- **Quoi** : pour 6 à 10 sites, Claude regarde d'abord les images webcam de 12 h des jours
  écoulés depuis le dernier passage et les étiquette **sans voir le score**
  (`sea_visible_from_summit`, `summit_in_cloud`, `clear`, `uncertain`) ; ensuite il capture les
  prévisions Open-Meteo (un appel par sommet, 70 s d'écart), rejoue V1 et les variantes, récupère
  la vérité METAR, ajoute les cas au jeu de données et écrit un compte rendu court.
- **Sites** : seule l'archive Skaping du Moucherotte est vérifiée. Première tâche : inventorier
  des webcams avec archive datée (Skaping, Windy, Roundshot, N'PY) sur Vercors, Chartreuse,
  Bauges, Jura, Massif central, Pyrénées.
- **Contrôle** : Alex revoit environ 10 % des étiquettes.
- **Où** : tâche planifiée locale (Mac allumé, accès au venv et au repo) plutôt que cloud.
- Les images ne sont pas republiées : seule l'étiquette et l'URL sont gardées. Conditions
  d'utilisation des webcams à vérifier.

## 7. Décisions attendues d'Alex

1. Valider le découpage Epic 12 / 13 et la porte de MEP (seuils).
2. Feu vert métier pour les changements de formule 12.1 à 12.3 (puis 12.4-12.5).
3. Ce que l'app affiche à J+3 et au-delà, et quand les modèles divergent : D1 interdit un verdict
   « incertain », mais l'étude montre qu'il faut un moyen de dire « on ne sait pas ».
4. Étiquetage webcam par Claude (avec contrôle par sondage) ou par Alex.
5. Boucle en tâche locale ou cloud.

## 8. Fichiers de l'étude

| Dossier | Contenu |
|---------|---------|
| `diagnostic/` | `rapport.md`, `diaglib.py` (copie paramétrable de la V1, verdicts identiques), `midis_v1.csv`, `portes.txt`, `contrefactuels.*`, `details_midis.txt`, `forecast_175h_detail.txt`, scripts `step*.py` |
| `verite-terrain/` | `verite_terrain_30j_2026-11-08_2026-12-07.csv`, `frequence_30j.json`, `replay_rows_5bassins.csv`, `v1_vs_verite_par_bassin.csv`, scripts `scripts/obs.py`, `label.py`, `eval43.py`, `freq30.py`, `compare.py` |
| `signaux/` | `signal_hours_9_15.csv`, METAR LFLS / LFLB / LSGG, scripts d'appel et d'analyse |
| `webcams/` | `notes.md` (inventaire partiel) |

Les données brutes (147 Mo de relevés et d'observations) restent hors du repo.
