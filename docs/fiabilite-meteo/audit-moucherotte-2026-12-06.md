# Pourquoi Cloudbreak a annoncé « Pas de nuages » au Moucherotte

**Incident du dimanche 6 décembre 2026.** La production a calculé 0 % aux neuf créneaux de la journée. À midi, une webcam du même versant du Vercors, à 3,84 km du Moucherotte, montre une mer de nuages étendue sur le bassin grenoblois et du ciel bleu au-dessus. Le phénomène que l’app cherche à prévoir était visible depuis cette crête voisine. La visibilité exactement au point coté 1 901 m reste sans observation directe dans cet audit. [Panorama de midi au Vertige des Cimes](https://skaping.s3.gra.io.cloud.ovh.net/lans-en-vercors/les-cretes/2026/12/06/large/12-00.jpg)

Le calcul passe à côté de la couche à deux endroits. Il interroge le fournisseur à un seul point en altitude et commence à chercher l’humidité vers 925 hPa. Ce jour-là, sur la vallée, le premier niveau examiné se trouvait déjà **au-dessus** de la couche humide. La présentation transforme ensuite cette absence de détection en promesse de soleil.

## Ce que l’app a effectivement servi

| Heure de Paris | Preuve |
|---|---|
| 11 h 50 | Depuis la Bastille, les bâtiments de Grenoble sont visibles sous un plafond gris qui masque les reliefs. La photo ne permet pas de mesurer la visibilité horizontale ni la hauteur du plafond. [Panorama de la Bastille](https://skaping.s3.gra.io.cloud.ovh.net/GrenobleBastille/2026/12/06/large/11-50.jpg) |
| 11 h 53 min 56 s | Les logs du backend de production 1.2.0 (`5f82421`) montrent une requête hebdomadaire pour le Moucherotte, un défaut de cache Redis, un appel Open-Meteo aux coordonnées du sommet avec HTTP 200, puis une réponse Cloudbreak 200. [Version publique du backend](https://api.cloudbreak-app.com/version) |
| 11 h 54 | La photo fournie porte l’heure 11 h 54 min 12 s. Sur la capture, la sélection de **20 h** et les tuiles « 81 % / 7 km/h / inversion non » concordent avec ce créneau dans le rejeu. La tuile du jour indique le maximum des neuf scores. En base, tous valent 0, y compris à midi. Les maxima des cinq premiers jours valent 0, 0, 0, 36 et 37, comme sur la capture. |
| 12 h 00 | Vue dégagée depuis le Vertige des Cimes, au-dessus d’une couche blanche continue. Plus au nord-ouest, l’aéroport Grenoble–Alpes–Isère rapporte à la même heure des nuages fragmentés à 600 pieds et un ciel couvert à 1 000 pieds au-dessus de l’aérodrome. Ce METAR corrobore un épisode régional. Son plafond concerne un autre site. [Webcams de Lans](https://skipass.lansenvercors.com/fr/webcams) · [METAR daté, LFLS](https://aviationweather.gov/api/data/metar?ids=LFLS&date=20261206_1100&hours=2&format=json) |

PostgreSQL conserve les neuf verdicts `none` avec une base de **5 000 m**. La clé Redis de ce calcul avait expiré lors de l’audit. Les entrées météo ci-dessous proviennent d’un nouvel appel à 12 h 41, suivi d’un sondage vertical complémentaire à 12 h 43. Les dates, URL, unités, coordonnées renvoyées et valeurs sont conservées dans [l’extrait météo rejouable](moucherotte-2026-12-06.json). La réponse brute reçue à 11 h 53 reste inconnue. Les sorties de production et le rejeu concordent sur les neuf créneaux.

## Où la couche a disparu

À midi, pour trois points interrogés via Open-Meteo en sélection automatique, le même code de production donne les résultats suivants. Les pourcentages de cette table désignent la couverture de nuages bas **prévue** sur une maille.

| Point demandé | Altitude renvoyée | Couverture basse | Écart T850 − T925 | Première altitude humide trouvée par Cloudbreak | Score pour le Moucherotte |
|---|---:|---:|---:|---|---:|
| Moucherotte | 1 862 m | 0 % | −2,2 °C | Aucune | 0 % |
| Grenoble-centre, point indicatif | 215 m | 93 % | +2,9 °C | Aucune | 0 % |
| Plaine de Claix | 244 m | 100 % | +3,2 °C | Aucune | 0 % |

**Le lieu.** Le backend demande uniquement 45,147603° N / 5,639453° E. Le fournisseur renvoie pour cette requête 45,127735° N / 5,6179295° E, soit environ 2,8 km au sud-ouest du sommet demandé. Le bassin observé depuis le Moucherotte se trouve de l’autre côté de la crête. À 11 h, le fournisseur prévoyait déjà 100 % de couverture basse à Grenoble et 0 % au point du sommet. Open-Meteo inclut explicitement le brouillard dans la variable de couverture basse. Une couverture faible au sommet peut même être favorable à la vue si la vallée est remplie. [Contrat Open-Meteo](https://open-meteo.com/en/docs) · [Appel du backend](../../backend/app/api/v1/endpoints/score.py)

**La verticale.** Profil du modèle au-dessus de Grenoble-centre à midi, altitudes au niveau de la mer. Le détecteur exige humidité ≥ 88 % et écart température–point de rosée < 2 °C.

| Niveau | Altitude | Humidité | Écart au point de rosée | Utilisé aujourd’hui |
|---|---:|---:|---:|---|
| 1 000 hPa | 294 m | 93 % | 1,0 °C | Non |
| 975 hPa | 497 m | 97 % | 0,5 °C | Non |
| 950 hPa | 707 m | 99 % | 0,1 °C | Non |
| 925 hPa | 924 m | 73 % | 4,4 °C | Oui |
| 850 hPa | 1 606 m | 47 % | 10,3 °C | Oui |

Les deux autres niveaux utilisés, 800 et 700 hPa, étaient secs également. Le profil de vallée situe la transition entre le dernier niveau humide et le premier sec vers **707–924 m**. Cette plage est une estimation du modèle. La webcam établit indépendamment la présence du phénomène. Sur le point du sommet, les niveaux 925 et 850 hPa retournés sont tous deux sous l’altitude locale renvoyée. Le code exploite pourtant leur différence de température pour déclarer « inversion non ». [Détecteur de couche](../../backend/app/services/weather_providers/open_meteo.py) · [Définition Open-Meteo des niveaux de pression](https://open-meteo.com/en/docs/single-runs-api)

**La décision.** Quand aucun des quatre niveaux ne satisfait ces deux seuils, le fournisseur interne retourne l’entier `5000`. La comparaison `5000 >= 1901` suffit pour renvoyer 0, avant même le contrôle de couverture basse à 45 %. Une base élevée réellement détectée reçoit le même code de présentation. Le mobile traduit ce code par « Pas de nuages aujourd’hui : ciel dégagé, profite bien du soleil » et dessine un soleil pour tout verdict `none`. Le serveur perd la distinction entre absence de détection et altitude estimée, puis l’application étend un verdict horaire à toute la journée. [Décision](../../backend/app/domain/score.py) · [Motif du verdict](../../backend/app/domain/score_context.py) · [Traduction](../../mobile/src/locales/fr.ts) · [Dessin de la carte](../../mobile/src/components/score-card/ScoreCard.tsx)

**Expérience de contrôle à midi.** Le simple déplacement de la requête vers Grenoble maintient le 0. Ajouter 1 000, 975 et 950 hPa au point du sommet maintient également le 0. En appliquant les seuils existants au profil densifié de Grenoble, en excluant les niveaux sous le terrain, la première détection arrive à 294 m. Injectée dans les autres données de Grenoble, elle fait passer l’heuristique à 80/100, et l’expérience équivalente à Claix donne 82/100. Ces résultats isolent les deux causes. Aucun des deux nombres ne constitue une probabilité validée ni une prévision à publier.

## Ce qu’on peut généraliser

Sur les 30 jours précédant le 6 décembre à midi, la production a écrit **2 646 prévisions horaires pour 10 sommets**. Parmi les 1 602 scores nuls, **1 260** avaient `cloud_base = 5000`, soit 79 % des zéros. Un appel hebdomadaire écrit 63 lignes et plusieurs appels peuvent couvrir le même sommet à la même échéance. Ce comptage mesure l’exposition à cette branche du code. Pour mesurer son taux d’erreur, il faut lui associer des observations indépendantes. Sur une fenêtre de 30 jours se terminant à l’heure de la capture, il y avait une seule validation terrain en production, et aucune pour le lot de l’incident.

**Contrôle sur d’autres journées.** Pour les quatorze jours précédant l’incident, j’ai retenu, par journée, le dernier score de midi pour le Moucherotte produit avant midi avec moins de 48 heures d’avance. Quatre dates répondent à ce critère et trois disposent d’une archive de midi consultable au Vertige des Cimes. C’est une comparaison au même point de vue voisin avec toutes les dates admissibles de la fenêtre.

| Date | Prévision de midi et avance | Observation depuis la crête voisine |
|---|---|---|
| 2 déc. | 0 %, 15 h 43 | Archive indisponible autour de midi. Cas sans étiquette. |
| 3 déc. | 0 %, 39 h 43 | Fond de vallée visible sous un ciel voilé. Aucun tapis étendu visible dans le bassin. [Panorama](https://skaping.s3.gra.io.cloud.ovh.net/lans-en-vercors/les-cretes/2026/12/03/large/12-00.jpg) |
| 4 déc. | 0 %, 16 min | Vallée largement visible, brume localisée et nuages en altitude. Le texte « pas de nuages » reste trompeur même quand le score de mer de nuages est plausible. [Panorama](https://skaping.s3.gra.io.cloud.ovh.net/lans-en-vercors/les-cretes/2026/12/04/large/12-00.jpg) |
| 5 déc. | 0 %, 15 h 11 | Bancs de nuages étendus mais fragmentés sous la crête. Cas partiel utile pour tester la continuité de la couche. [Panorama](https://skaping.s3.gra.io.cloud.ovh.net/lans-en-vercors/les-cretes/2026/12/05/large/12-00.jpg) |

Autres limites qui affectent la fiabilité du produit :

- **Sommet dans le nuage.** L’algorithme compare la *base* à l’altitude du sommet. Une couche épaisse peut commencer en vallée et englober l’observateur. Il manque l’estimation de son sommet, l’éventuelle seconde couche et la visibilité sur le site.
- **Pression.** À midi, le fournisseur donnait 824,1 hPa au sol au Moucherotte et 1 033,4 hPa ramenés au niveau de la mer. Le code compare la première valeur à des seuils anticycloniques de 1 010–1 025 hPa. Cette composante de 10 % pénalise systématiquement ce type de sommet. Elle n’intervient qu’après les deux blocages. [Composantes du score](../../backend/app/domain/score_components.py)
- **Données incomplètes.** Une variable absente ou un tableau trop court reçoit une valeur par défaut, dont 0 % pour la couverture basse. Une valeur horaire explicitement nulle lève une erreur. La qualité de données dépend donc de la forme de l’absence. Le client accepte aussi des champs de score manquants avec des valeurs par défaut. [Normalisation météo](../../backend/app/services/weather_providers/open_meteo.py) · [Normalisation mobile](../../mobile/src/services/mockData/score.ts)
- **Désaccord des modèles.** Le contrôle avec AROME France explicite donnait aussi un contraste à midi, 0 % au sommet et 86 % en ville. À 20 h en ville, AROME annonçait 0 % contre 99 % avec la sélection automatique. La photo de midi ne permet aucun arbitrage pour le soir. Une prévision à 20 h doit garder son heure et son incertitude. [Modèles Météo-France via Open-Meteo](https://open-meteo.com/en/docs/meteofrance-api)
- **Retour terrain.** « As-tu vu la mer de nuages ? » est associé à la prédiction sélectionnée à l’écran, qui peut porter sur le soir ou un autre jour. Un « oui » décrit la présence du phénomène, y compris quand Cloudbreak prévoyait zéro. Pour exploiter ces retours, il faut garder séparément l’heure et le point de l’observation, la prévision connue à l’époque et l’événement observé. [Écran d’accueil](../../mobile/src/app/(tabs)/index.tsx) · [Modèle de validation](../../backend/app/models/terrain_validation.py)

## Ordre de correction et critères de réussite

Pour cet épisode, une carte explicable pourrait dire à midi « Couche basse étendue sur Grenoble. Haut de couche estimé entre 700 et 925 m. Mer de nuages visible à midi depuis la crête voisine du Vertige des Cimes. » Cette dernière phrase suppose une observation effectivement consultée et horodatée. À 20 h, la carte devrait signaler le désaccord des modèles sur la persistance de la couche et présenter ce créneau comme une prévision. Le météogramme de meteoblue est un bon comparateur pour le pilote : il montre la densité nuageuse par altitude et l’altitude moyenne de sa maille. L’avantage à démontrer pour Cloudbreak est de relier ce profil de vallée à un point de vue nommé, un horaire et une observation vérifiable. [Lecture du météogramme meteoblue](https://content.meteoblue.com/en/private-customers/website-help/forecast/meteograms/5-days)

| Priorité | Changement proposé | Critère vérifiable |
|---|---|---|
| 1. Rendre l’affichage fiable | Séparer une couche détectée au-dessus du sommet, une couverture basse faible et une couche indéterminée. Afficher l’heure de la prévision et la zone concernée. Réserver « ciel dégagé » à un signal cohérent sur la couverture totale. Lorsque les entrées sont insuffisantes, afficher « Prévision incertaine » sans pourcentage ni pictogramme de soleil. | Le cas du 6 décembre ne peut plus promettre du soleil sur Grenoble. Une couche réellement au-dessus du sommet affiche son altitude estimée. Un vrai ciel clair en vallée et en altitude conserve un verdict de mer de nuages très improbable. Vérifier les deux langues, la tuile du jour, les écrans de détail, les caches et les clients mobiles déjà publiés. |
| 2. Détecter le phénomène depuis le bon point de vue | Pour le pilote Moucherotte, définir les secteurs de vallée visibles, dont Grenoble et Claix. Y estimer l’étendue horizontale, la base et le haut de la couche avec des niveaux plus fins, les champs de surface et des altitudes en mètres au-dessus de la mer. Au sommet, vérifier séparément le dégagement et la visibilité. Masquer les niveaux souterrains. Employer la pression ramenée au niveau de la mer pour la composante synoptique. | Le 6 à midi, le calcul identifie la couche basse et la possibilité de la voir depuis la crête. Le 3 et le 4 ne deviennent pas des alertes favorables. Le 5 conserve la distinction « couche fragmentée ». Tester aussi plafond au-dessus du sommet, sommet noyé, vallée voisine hors du champ de vue, données partielles et désaccord de modèles. |
| 3. Prouver le gain avant de publier le pourcentage | Faire tourner les deux versions sur les mêmes prévisions datées. Comparer à un repère simple « couche en vallée et sommet dégagé ». Archiver modèle, heure d’émission et de validité, mailles, altitudes, variables décisives, raison du verdict et version de l’algorithme. Apparier les webcams datées et observations terrain. | Mesurer les mers de nuages manquées, les fausses alertes, la couverture des verdicts incertains et les effectifs par vallée, épisode et horizon. Pour réintroduire une probabilité chiffrée, vérifier la calibration par tranche et le score de Brier sur des épisodes tenus à part. Publier le gain et son incertitude avant d’utiliser le nouveau calcul pour les notifications. |

Pour le pilote, distinguer au minimum « mer continue visible », « bancs partiels », « sommet dans la couche », « absence de mer visible » et « observation inexploitable ». Étiqueter les images sans regarder le score, conserver ensemble les heures d’un même épisode lors du partage entraînement/évaluation et renouveler le contrôle sur d’autres massifs. Comparer demain matin à la prévision disponible la veille au soir. Pour le diagnostic à l’heure courante, comparer séparément aux observations les plus récentes. Le choix historique de 45 % avait explicitement été documenté comme un arbitrage produit local. Le modifier seul ne débloque pas cet incident. [Décision de seuil](../../backend/docs/decision-cloud-cover-low-threshold.md)

## Rejouer le verdict de production

Les suites ciblées existantes ont passé **98 tests backend** (score, composantes, contexte, fournisseur et cache) et **42 tests mobiles** sur le code publié en 1.0.2 (carte, localisation française et client de score). Le rejeu ci-dessous reproduit les neuf lignes en base. Ces contrôles valident le chemin logiciel actuel. Les images datées mettent en évidence l’erreur météorologique qu’ils laissent passer.

Depuis le dossier `backend/`, dans son environnement Python, cet extrait lit le relevé figé dans le dépôt. Il ne fait aucun appel réseau. Les altitudes et les verdicts de comparaison proviennent du lot de production.

```python
import json
from pathlib import Path

from app.domain.score import calculate_score
from app.services.weather_providers.open_meteo import OpenMeteoProvider

case = json.loads(Path("../docs/fiabilite-meteo/moucherotte-2026-12-06.json").read_text())
hourly = next(s["hourly"] for s in case["forecasts"] if s["request_type"] == "exact")
for i, hour in enumerate(case["production"]["hours"]):
    row = hourly["time"].index(f"2026-12-06T{hour:02d}:00")
    weather = OpenMeteoProvider._weather_from_hourly(hourly, "2026-12-06", row)
    result = calculate_score(weather, case["summit"]["altitude_m"])
    assert result["score"] == case["production"]["scores"][i]
    assert result["verdict"] == case["production"]["verdicts"][i]
    assert result["cloud_base"] == case["production"]["cloud_base_m"][i]
```
