# Fiabilité avant lancement public · Vercors et Bauges

**Décision recommandée le 6 décembre 2026.** Différer la campagne d’influence. Le défaut se reproduit dans un deuxième bassin, à un belvédère où la webcam se trouve à environ 2 m des coordonnées de l’app. Sur les quatre mers continues pour lesquelles on dispose à la fois d’une image et d’une vraie prévision de production antérieure à midi, la dernière prévision disponible valait chaque fois 0 %. Le pilote le plus prometteur consiste à confirmer une couche en vallée à partir d’une observation récente et à vérifier indépendamment si le sommet émerge.

## Ce qui a été vérifié

Du 7 novembre au 6 décembre inclus, un créneau de midi par jour et par site, dates fixées avant comparaison. Au Moucherotte, le témoin est le Vertige des Cimes à 3,84 km, sur la crête voisine. Au Belvédère du Revard, on voit le lac du Bourget depuis le point de vue du produit. Les 30 images du Revard et 13 du Vercors étaient disponibles à midi ou dans une tolérance de dix minutes. L’archive de Lans manque du 16 novembre au 2 décembre inclus. Ces 17 cas restent hors des dénominateurs. [Webcams de Grand Lac](https://grand-lac.fr/information/webcam) · [Webcams des Montagnes de Lans](https://skipass.lansenvercors.com/fr/webcams)

J’ai classé les images avant de comparer les sorties des règles candidates. Sur **43 images**, 8 montrent une couche continue sous le point de vue, 7 des bancs partiels, 17 un bassin visible sans tapis étendu et 11 une vue bouchée. Une vue bouchée décrit ce qu’aurait vu un visiteur à cet instant. Des nuages peuvent exister en dessous. Il s’agit d’une seule lecture visuelle, avec quatre dates de Lans déjà examinées au premier audit. Les images sont liées dans le CSV pour permettre une seconde lecture indépendante. Les journées consécutives peuvent appartenir au même épisode.

**Production.** Pour chaque midi, dernière prévision enregistrée avant l’échéance, sans utiliser un calcul postérieur. On peut en apparier 13 aux images, dont 4 mers continues. Les résultats confirment un problème sur des prévisions réellement produites. Ils ne renseignent pas sur le nombre d’utilisateurs ayant effectivement regardé chaque carte.

**Rejeu du logiciel.** Même code de score que le backend 1.2.0, appliqué aux champs horaires de l’archive historique Open-Meteo Best Match au point du sommet. Cette archive assemble les premières échéances de modèles successifs. Elle permet de tester l’algorithme sur 43 cas mais ne restaure pas le lot exact reçu par chaque téléphone. [Archive Historical Forecast](https://open-meteo.com/en/docs/historical-forecast-api)

**Prévoir la veille.** Pour les expériences AROME, j’ai récupéré les sorties archivées d’un calcul précis, initialisé à 12 UTC la veille (23 h d’avance sur midi local) ou à 06 UTC le matin (5 h d’avance). L’heure d’initialisation précède la publication du modèle. Une sortie de la veille manque pour le 16 novembre. [Archive Single Runs](https://open-meteo.com/en/docs/single-runs-api)

## Le classement actuel donne parfois la préférence au sommet bouché

Dans le rejeu, les **8 mers continues obtiennent exactement 0/100**. Les **11 vues bouchées obtiennent toutes de 31 à 37/100**. Un bas de couche sous le sommet favorise le calcul même quand l’observateur est dans le nuage. Inversement, un sommet au sec déclenche souvent la base fictive de 5 000 m quand la vallée est remplie. Cela explique comment le classement entre deux sorties peut s’inverser, même avant d’aborder la calibration d’un pourcentage.

Le Revard offre un contrôle particulièrement parlant. Pour le **5 décembre à midi**, la prévision émise le 29 novembre valait **79 %** (133 h d’avance). Le calcul du 2 décembre l’a abaissée à **0 %** (70 h d’avance), dernière prévision de midi présente en production. Les cartes de 14 h et 16 h ont aussi été ramenées à 0. La caméra montre la mer sous le belvédère aux trois heures. Une nouvelle exécution plus proche de l’échéance peut donc dégrader une bonne indication. [Midi](https://skaping.s3.gra.io.cloud.ovh.net/grand-lac/revard/2026/12/05/large/12-00.jpg) · [14 h](https://skaping.s3.gra.io.cloud.ovh.net/grand-lac/revard/2026/12/05/large/14-00.jpg) · [16 h](https://skaping.s3.gra.io.cloud.ovh.net/grand-lac/revard/2026/12/05/large/16-00.jpg)

## Les correctifs mis à l’épreuve

Les fractions ci-dessous indiquent le nombre de signaux favorables dans chaque type de scène. Une bonne règle détecte les mers continues et évite les sorties bouchées. Les bancs partiels sont affichés séparément pour que chacun puisse juger la promesse produit correspondante.

| Configuration, deux sites à midi | Mer continue | Bancs partiels | Bassin sans mer étendue | Vue bouchée |
|---|---:|---:|---:|---:|
| Backend actuel rejoué, verdict favorable ≥ 70 | 0/8 | 0/7 | 0/17 | 0/11 |
| Best Match, deux points de vallée couverts | 3/8 | 1/7 | 4/17 | 4/11 |
| Même règle, avec contrôle du sommet | 1/8 | 0/7 | 3/17 | 1/11 |
| Même règle, avec profil vertical fin des deux vallées | 1/8 | 0/7 | 0/17 | 0/11 |
| AROME de la veille, vallée + contrôle du sommet | 0/8 | 0/7 | 1/16 | 0/11 |
| AROME du matin, vallée + contrôle du sommet | 2/8 | 0/7 | 0/17 | 0/11 |

La seule réussite du profil fin est précisément le **Moucherotte le 6 décembre**, qui a motivé la règle. En retirant les quatre images de Lans déjà vues, il détecte **0 des 7** autres mers continues. Le 14 novembre au Revard, AROME du matin prévoyait 0 % de nuages bas aux deux points de vallée tandis que le panorama montre une couche étendue. Un changement de fournisseur ou l’ajout de niveaux verticaux ne suffisent donc pas à valider un lancement. [Revard, 14 novembre](https://skaping.s3.gra.io.cloud.ovh.net/grand-lac/revard/2026/11/14/large/12-00.jpg)

**Règles testées.** Pour chaque sommet, deux points bas distincts dans le bassin visible. Couverture basse ≥ 55 % sur chacun. Pour le contrôle du sommet, humidité à 2 m < 90 % et précipitations horaires < 0,2 mm. Pour le profil fin, examiner 1 000, 975, 950, 925, 900, 875, 850, 800 et 700 hPa au-dessus du terrain. Exiger une première couche humide (RH ≥ 88 % et écart au point de rosée < 2 °C) puis un niveau sec au moins 150 m sous le sommet, dans les deux profils. Ces critères ont été fixés avant la lecture des résultats candidats. La marge de 150 m reste à valider sur le terrain.

## Un signal de terrain améliore la décision à court terme

Le terrain de Chambéry–Aix (LFLB, altitude 234 m) se situe dans le même bassin, à environ 8,7 km du belvédère. Pour chacun des 30 midis du Revard, j’ai pris le dernier METAR entre 11 h et 11 h 30 locales. Dans les 30 cas, il était horodaté **11 h 30**, soit 30 minutes avant la photo. J’ai conservé la partie observée du bulletin, écarté les tendances prévues et converti les plafonds BKN/OVC de pieds au-dessus de l’aérodrome en mètres au-dessus de la mer. Le test exige une base au moins 150 m sous le belvédère. Cette extension est exploratoire, définie après l’évaluation des modèles. [Archive de l’Iowa Environmental Mesonet](https://mesonet.agron.iastate.edu/request/download.phtml) · [Fiche de station LFLB](https://aviationweather.gov/api/data/stationinfo?ids=LFLB&format=json)

| Revard uniquement | Mer continue | Bancs partiels | Bassin sans mer étendue | Vue bouchée |
|---|---:|---:|---:|---:|
| AROME du matin, vallée + contrôle du sommet | 1/6 | 0/5 | 0/12 | 0/7 |
| Plafond bas observé à l’aéroport | 4/6 | 2/5 | 0/12 | 4/7 |
| Plafond observé + contrôle AROME du sommet | **4/6** | **0/5** | **0/12** | **1/7** |

La combinaison donne cinq signaux favorables, quatre corrects et une vue bouchée. Les 30 jours d’un seul bassin ne suffisent pas pour en déduire une précision généralisable. Cette méthode bénéficie d’une observation récente et répond à la question « partir maintenant ». L’utiliser pour évaluer ce que l’on savait la veille introduirait une information future.

Trois cas expliquent ce qu’il reste à résoudre :

- **7 novembre, fausse alerte.** Le plafond à l’aéroport est estimé à 1 301 m. Le modèle donne 82 % d’humidité au sommet et aucune pluie. Pourtant la webcam montre le belvédère pris dans la couche. Il faut une meilleure indication de son *sommet* ou une mesure indépendante du dégagement en altitude. [Image du 7 novembre](https://skaping.s3.gra.io.cloud.ovh.net/grand-lac/revard/2026/11/07/large/12-00.jpg)
- **27 novembre, mer manquée de six mètres dans la règle.** La base observée est à environ 1 362 m. L’app référence le belvédère à 1 506 m, donc le seuil tombe à 1 356 m. Grand Lac décrit le site à 1 530 m. L’écart entre les deux altitudes dépasse l’écart qui fait basculer le verdict. Le bulletin code les hauteurs par centaines de pieds. Un verdict binaire au mètre près donne une précision trompeuse. Cette sensibilité justifie une zone d’incertitude et un contrôle de l’altitude exacte du point de vue. [Image du 27 novembre](https://skaping.s3.gra.io.cloud.ovh.net/grand-lac/revard/2026/11/27/large/12-00.jpg) · [Altitude publiée par Grand Lac](https://grand-lac.fr/au-quotidien/amenagement-et-developpement-du-territoire/tourisme/les-infrastructures-touristiques-et-de-loisirs)
- **28 novembre, seconde mer manquée.** La station signale des nuages épars (SCT034). La vue depuis le belvédère montre un tapis étendu. Une mesure ponctuelle peut sous-représenter la couverture du lac. [Image du 28 novembre](https://skaping.s3.gra.io.cloud.ovh.net/grand-lac/revard/2026/11/28/large/12-00.jpg)

## Décision de mise sur le marché

1. **Corriger la carte publique en premier.** Donner au verdict un objet, une zone, une heure et une raison lisibles. Un 0 % accompagné d’un soleil exige des données qui soutiennent cette affirmation. Si la couche ou le dégagement du sommet restent indéterminés, l’écran peut dire « Couche possible en vallée · visibilité depuis le sommet incertaine ». Réserver une probabilité chiffrée à un résultat calibré.
2. **Tester deux promesses distinctes.** Pour « partir maintenant », utiliser des observations locales horodatées et vérifier que le sommet émerge. Pour « préparer demain matin », figer le bulletin réellement disponible la veille. Une station éloignée ou hors du bassin peut renseigner le contexte régional et ne doit pas recevoir le poids d’un témoin local.
3. **Conditionner la campagne à une évaluation prospective.** Geler les règles avant de collecter de nouveaux épisodes, ajouter un troisième bassin et tester le lever du jour ainsi que midi. Garder les anciennes prévisions à chaque émission. Faire relire les images sans le score. Publier séparément mers ratées, sorties recommandées à tort, cas indéterminés, effectifs et horizons. Convenir avant l’essai du taux de sorties ratées acceptable pour un randonneur qui se déplace. Les résultats actuels motivent une bêta terrain, pas une promesse commerciale de précision.

[Comparaison datée et annotée, 60 lignes CSV](comparaison-deux-bassins-2026-12-06.csv) · [Entrées météo figées et historique des prévisions de production, JSON compressé](entrees-deux-bassins-2026-12-06.json.gz) · [Premier audit et reproduction du cas Moucherotte](audit-moucherotte-2026-12-06.md)

Dans le CSV, une cellule vide signifie « indisponible ». Les colonnes `hist` correspondent au rejeu horaire, `prior` au calcul AROME de la veille, `morning` à celui du matin. Le champ `persistance_image` indique si une mer continue était visible la veille à midi quand l’image existe. Les extractions de production portent uniquement sur les deux sommets, sans donnée de compte.
