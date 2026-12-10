# Observation J0 : quelle source en temps réel pour la production ? (2026-12-10)

Note de décision pour Alexandre, suite de la story 12.5 (PR backend #76, commit `faac8fc`).
Rien n'est codé ni branché. Aucun compte n'a été créé ni aucune clé demandée : seules des pages
publiques ont été lues, plus deux appels publics sans clé (AWC, MeteoSwiss) pour mesurer le délai.

## En bref

1. **Plafond de l'aéroport** : METAR via l'API de l'Aviation Weather Center (NOAA). Domaine public,
   sans clé, une seule requête pour les 5 aéroports, METAR reçus 2 à 6 min après l'observation.
   En secours : IEM (même donnée, autre chemin, domaine public aussi).
2. **Humidité d'altitude** : API Météo-France « Données publiques d'observation » (DPObs), valeur
   horaire, pour Chamrousse, le Mont du Chat et Chastreix. Licence Ouverte 2.0, qui autorise
   l'usage commercial en toutes lettres. MeteoSwiss open data (CC BY 4.0) pour La Dôle.
3. **Pas de secours pour la station.** Sans humidité, la règle ne conclut pas : c'est V1 seul,
   comportement déjà codé dans `observed_state`.
4. **Cache Redis** `weather:obs:v1:metar:{ICAO}` et `weather:obs:v1:station:{source}:{id}`,
   TTL de 10 min (2 min après une panne). Un check coûte 2 lectures Redis. Il y a au plus
   5 appels externes par tranche de 10 min, quel que soit le nombre d'utilisateurs.
5. **Seule action qui bloque** : Alexandre crée le compte Météo-France (gratuit, nominatif) et sa
   clé, puis vérifie que les trois stations sont diffusées en temps réel.

## 1. Ce qu'il faut observer

La règle de `app/domain/observation.py` a besoin de deux mesures par bassin :

- **le plafond de l'aéroport de vallée** (METAR : couche BKN/OVC/VV et sa hauteur) ;
- **l'humidité relative d'une station d'altitude** proche du sommet.

Mer observée si le plafond est sous min(sommet − 100 m, station − 50 m) et que la station est au
sec (HR ≤ 85 %). Pas de mer si la station est dans le nuage (HR ≥ 97 %) ou s'il n'y a aucune
couche sous le sommet. Sinon l'état est inconnu et V1 s'applique seul. L'observation ne sert que
si le créneau visé tombe dans les 2 h qui la suivent (`MAX_LEAD`) : elle ne concerne que les
checks du jour même.

**Ce que vaut le signal (banc 12.5, observation prise 2 h avant le créneau)** :

| Jeu | V1 détectées | V1 annonces justes | Observé détectées | Observé annonces justes |
|-----|--------------|--------------------|-------------------|-------------------------|
| Réglage | 39/149 (26 %) | 39/48 (81 %) | 111/149 (74 %) | 111/129 (86 %) |
| Validation | 38/118 (32 %) | 38/51 (75 %) | 93/118 (79 %) | 93/112 (83 %) |

Limite : la vérité du banc est construite avec les mêmes METAR et les mêmes stations. Le banc
mesure donc surtout la persistance de la situation sur 2 h, pas la justesse des sources. Le seul
contrôle indépendant est la webcam : 5 mers sur 8 détectées, 5 annonces justes sur 7 (35 midis).

**Bassins et capteurs** (altitudes relevées dans les données du banc) :

| Bassin | Sommet (alt.) | Aéroport METAR (alt.) | Station d'altitude (alt.) | Source station |
|--------|---------------|-----------------------|---------------------------|----------------|
| Grenoble | Moucherotte (1 901 m) | LFLS (386 m) | Chamrousse 38567002 (1 730 m) | Météo-France |
| Chambéry | Belvédère du Revard (1 506 m) | LFLB (239 m) | Mont du Chat 73051001 (1 496 m) | Météo-France |
| Annecy | Crêt de Châtillon (1 702 m) | LFLP (463 m) | Mont du Chat 73051001 (1 496 m) | Météo-France |
| Genève | La Dôle (1 678 m) | LSGG (416 m) | La Dôle `dol` (1 670 m) | MeteoSwiss |
| Clermont | Puy de Dôme (1 464 m) | LFLC (330 m) | Chastreix 63098001 (1 385 m) | Météo-France |

LFLS (Grenoble-Isère) est à Saint-Étienne-de-Saint-Geoirs, dans la plaine de la Bièvre, et non
dans le Grésivaudan. AWC n'a rien renvoyé pour LFLG (Le Versoud) : cet aérodrome n'a
probablement pas de METAR, à confirmer.

**Disponibilité mesurée sur le banc** (réglage + validation, 129 jours, créneaux de 7 h à 17 h,
METAR de moins de 70 min) : 100 % des créneaux pour LFLS, LFLB, LFLP et LSGG, 99,8 % pour LFLC.
Les cinq aéroports émettent un METAR toutes les 30 min, presque toujours en mode `AUTO`
(télémètre de nuages), y compris de jour. L'humidité horaire des stations est présente à 100 %
dans les fichiers quotidiens du banc. Il reste à vérifier qu'elle l'est aussi en temps réel
(§ 3.1).

## 2. Mesure 1 : le plafond (METAR)

### 2.1 NOAA Aviation Weather Center (AWC) — recommandé

- **Accès** : `GET https://aviationweather.gov/api/data/metar?ids=LFLS,LFLB,LFLP,LSGG,LFLC&format=json`.
  Pas de compte ni de clé. AWC demande un User-Agent propre à l'application.
- **Licence** : la page d'avertissement du NWS indique que ses informations sont « in the public
  domain, unless specifically noted otherwise, and may be used without charge for any lawful
  purpose ». Conditions : ne pas s'en attribuer la paternité, ne pas laisser croire à un soutien
  du NWS, ne pas présenter une donnée modifiée comme officielle.
  **Nuance** : la même page précise que les informations de tiers sont utilisées sous licence de
  leur producteur. Les METAR français sont produits par Météo-France et les METAR suisses par
  MeteoSwiss/Skyguide, puis échangés mondialement par l'OMM. La politique de données de l'OMM
  (résolution 1, 2021) classe les données « core » comme réutilisables sans frais ni condition,
  mais je n'ai pas trouvé de texte qui range explicitement les METAR de ces aéroports dans cette
  catégorie. Le risque juridique est faible (les METAR sont rediffusés partout, IEM les met dans
  le domaine public, des API payantes les revendent), mais il n'est pas nul. Il diminue encore si
  l'app n'affiche pas le METAR brut et ne s'en sert que comme entrée du score.
- **Délai réel** (mesuré le 2026-12-10 vers 10 h 30 UTC) : METAR reçu par AWC 2 à 6 min après
  l'heure d'observation (LFLP, LFLC, LSGG vers 2 min 30 ; LFLS, LFLB vers 6 min). Les cinq aéroports
  sont servis, toutes les 30 min (Genève à :20 et :50). Au moment d'un check, le METAR a donc
  entre 2 et 36 min.
- **Quotas** : 100 requêtes/min, 400 entrées par réponse, et la consigne de garder des requêtes
  limitées en volume et en fréquence. Un dépassement entraîne un blocage.
- **Stabilité** : service fédéral sans engagement de disponibilité. Une page d'état existe.
- **Format** : JSON avec `obsTime`, `elev` (m), `clouds[{cover, base}]` (base en pieds au-dessus de
  l'aérodrome) et `rawOb`. Le parseur doit convertir en mètres au-dessus de la mer, comme le fait
  déjà `parse_iem_metar` dans le banc.

### 2.2 Iowa Environmental Mesonet (IEM) — secours

- **Accès** : `cgi-bin/request/asos.py` (CSV, colonnes `skyc1-4`, `skyl1-4`, `relh`, `metar`). Pas
  de clé. C'est la source déjà utilisée par le banc.
- **Licence** : « The materials found on this website are in the public domain and may be used
  freely by anyone for any lawful purpose. » Citer l'IEM est apprécié. Même nuance d'origine que
  pour AWC.
- **Délai** : ingestion en temps réel, environ 10 min de décalage.
- **Quotas** : limite par adresse IP (réponses 429/503). Depuis le 2026-04-21, une requête par
  seconde et par IP, avec la consigne de faire une requête horaire pour toutes les stations.
- **Stabilité** : service universitaire sans garantie. Bon secours, mauvaise source principale :
  il est pensé pour l'historique, pas pour des appels à la demande.

### 2.3 Autres sources METAR écartées

- **CheckWX** (payant, 1 à 38 $/mois, 200 requêtes/jour à l'essai) : revend les données NOAA
  (ses conditions citent la NOAA comme source tierce). N'apporte rien face à AWC, sinon un support
  payant.
- **Météo-France open data** : DPObs ne diffuse que des stations au sol, pas de METAR.
- **Ogimet** et les sites de passionnés : pas d'API documentée ni de licence de réutilisation.

## 3. Mesure 2 : l'humidité d'altitude

### 3.1 Météo-France, API « Données publiques d'observation » (DPObs) — recommandé (4 bassins sur 5)

- **Licence** : Licence Ouverte Etalab 2.0 sur les données du réseau « Radome étendu ». La page de
  licence autorise explicitement à « l'exploiter à titre commercial, par exemple en la combinant
  avec d'autres informations ou en l'incluant dans son propre produit ou application ».
  **Obligations** : ne pas altérer ni dénaturer la donnée, citer la source (Météo-France) et la
  date de dernière mise à jour.
- **Compte et clé** : compte nominatif obligatoire sur le portail, souscription gratuite à l'API,
  acceptation des CPU. Accès par clé statique (plus simple) ou par OAuth2 (jeton renouvelé toutes
  les heures). La clé est strictement réservée à l'application et ne doit jamais être divulguée.
  Elle doit donc rester côté backend, jamais dans l'app. Le compte est désactivé après 3 ans
  d'inactivité.
- **Délai** (documenté, non mesuré faute de clé) : observation horaire publiée à l'heure ronde
  + 10 min, observation 6 min publiée toutes les 6 min. La valeur horaire a donc entre 10 et 70 min
  au moment d'un check. Rétention de 24 h, pas d'archive.
- **Quotas** : non publiés. La licence dit seulement qu'ils limitent « par seconde / minute /
  jour, soit le nombre de requête, soit la bande passante » et qu'ils peuvent changer à tout
  moment. Le chiffre réel se lit dans « Mes API » une fois le compte créé.
- **Requêtes** : une station par appel
  (`/public/DPObs/station/horaire?id_station=<8 chiffres>&format=geojson`), donc 3 appels pour
  couvrir 4 bassins (le Mont du Chat sert Chambéry et Annecy). Champs utiles : `u` (humidité),
  `t`, `validity_time`.
- **Stabilité** : aucun niveau minimal de disponibilité. Météo-France met l'API à disposition « au
  mieux de ses possibilités », avec des interruptions possibles pour maintenance et une
  suspension en cas d'abus.
- **À vérifier avec le compte** : les trois stations (38567002, 73051001, 63098001) figurent-elles
  dans `/liste-stations` ? Le banc les lit dans les fichiers quotidiens, et je n'ai pas pu
  confirmer qu'elles sont aussi diffusées en temps réel.
- **Horaire ou 6 min** : la règle a été calibrée sur des valeurs horaires. Je recommande l'horaire
  pour commencer. Le 6 min serait plus frais, mais il faudrait d'abord vérifier sur le banc que les
  seuils tiennent.

### 3.2 MeteoSwiss open data (SwissMetNet) — recommandé pour Genève

- **Licence** : les données ouvertes de MeteoSwiss sont réutilisables sans restriction, « even
  commercially », sous CC BY 4.0. Obligation : citer « Source: MeteoSwiss » (« Source :
  MétéoSuisse ») sans laisser croire à un soutien de MeteoSwiss.
- **Accès** : aucun compte, aucune clé. Fichier par station via l'API STAC de swisstopo,
  `https://data.geo.admin.ch/ch.meteoschweiz.ogd-smn/dol/ogd-smn_dol_t_now.csv` (valeurs 10 min).
- **Délai** : fichier mis à jour toutes les 10 min, interrogation conseillée à partir de xx:x9.
  Le 2026-12-10, à 10 h 32 UTC, le fichier `t_now` datait de 10 h 28 UTC.
- **Quotas** : pas de chiffre. Les usages excessifs sont interdits, en particulier le
  téléchargement à haute fréquence du même contenu. Un appel toutes les 10 min reste dans l'usage
  normal.
- **Stabilité** : pas de garantie de disponibilité. La mise à jour peut être réduite en cas de
  crise, et un niveau de service supérieur passe par un contrat (« Sales & Support »).
- **Couverture** : La Dôle seulement (1 bassin sur 5).

### 3.3 Autres sources de stations écartées

- **Fichiers quotidiens Météo-France** (meteo.data.gouv.fr, utilisés par le banc) : même licence,
  mais publiés une fois par jour. Trop lents pour le J0.
- **SYNOP via DPObs** : toutes les 3 h avec environ 1 h de retard. Trop lent.
- **Infoclimat** : clé obligatoire. La licence dépend de chaque station, et la page open data
  classe en usage commercial une « réutilisation sur un site/app à but lucratif ou sous
  abonnement ». Les stations Météo-France qu'elle reprend n'apportent rien de plus que DPObs, et
  les stations amateurs (StatIC) seraient à valider une par une.
- **ROMMA** et autres réseaux associatifs : licence non trouvée. Exclus sans accord écrit.

## 4. Tableau comparatif

| Source | Mesure | Usage commercial | Compte / clé | Délai réel | Quotas | Bassins | Stabilité | Effort |
|--------|--------|------------------|--------------|------------|--------|---------|-----------|--------|
| **NOAA AWC** | METAR | Oui : domaine public NWS, avec une nuance sur l'origine tierce | Aucun | 2 à 6 min (mesuré) | 100 req/min | 5/5 | Service fédéral, sans SLA | Faible : 1 requête JSON |
| **IEM** | METAR | Oui : domaine public, même nuance | Aucun | ~10 min | 1 req/s par IP | 5/5 | Universitaire, sans garantie | Faible : CSV déjà parsé par le banc |
| **Météo-France DPObs** | Humidité station | Oui : Licence Ouverte 2.0, écrit en toutes lettres | Compte nominatif et clé, gratuits | H+10 min (horaire), 6 min (doc) | Non publiés, modifiables | 4/5 (3 stations) | Sans SLA, « au mieux » | Moyen : auth, 1 requête par station |
| **MeteoSwiss OGD** | Humidité station | Oui : CC BY 4.0, « even commercially » | Aucun | ~10 min (mesuré) | Usage raisonnable | 1/5 | Sans SLA | Faible : 1 CSV |
| CheckWX | METAR | Payant, revend la NOAA | Clé | — | 200 à 500 000/jour selon l'offre | 5/5 | Commercial | Faible, sans intérêt |
| Infoclimat | Stations | Selon la station ; l'abonnement compte comme commercial | Clé | — | — | Partiel | Associatif | Écarté |
| Fichiers MF quotidiens | Humidité station | Oui : Licence Ouverte | Aucun | J+1 | — | 4/5 | — | Trop lent |

## 5. Recommandation

- **Principal METAR** : AWC, une requête pour les 5 aéroports, qui remplit les 5 clés d'un coup.
- **Secours METAR** : IEM, appelé seulement si AWC échoue ou renvoie un METAR de plus de 70 min
  (le seuil `max_age_min` du banc).
- **Station** : Météo-France DPObs horaire pour Grenoble, Chambéry, Annecy et Clermont ;
  MeteoSwiss `t_now` pour Genève. Pas de secours : sans station, l'état observé est inconnu et
  c'est V1 seul.
- **Panne d'une source** : pas d'erreur côté utilisateur. Le check retombe sur V1, et un
  marqueur d'indisponibilité est gardé 2 min pour ne pas insister.

### Intégration (indicative, rien n'est codé)

- Protocole `ObservationProvider` dans `app/domain/`, sur le modèle de `WeatherProvider` : il
  renvoie l'`Observation` déjà définie dans `app/domain/observation.py`.
- Un service de cache `app/services/observation.py` et quatre petits clients dans
  `app/services/observation_providers/` (AWC, IEM, Météo-France, MeteoSwiss). Tests sur réponses
  enregistrées, sans réseau.
- Une variable d'environnement pour la clé Météo-France (nom à fixer au moment du câblage, puis
  à ajouter dans `backend/.env.example` et `docs/ops-variables-env.md`).
- Un rattachement sommet → bassin. Le catalogue compte 23 782 sommets et le banc n'en couvre que
  5 (voir les questions ouvertes).
- Effort estimé : une story backend. Le mobile ne change que si l'app affiche « observé ».

### Coût par check et cache Redis

| Clé | Contenu | TTL | Remplie par |
|-----|---------|-----|-------------|
| `weather:obs:v1:metar:{ICAO}` | heure d'observation, altitude de l'aérodrome, couches en m au-dessus de la mer, ciel clair, METAR brut | 600 s | 1 appel AWC pour les 5 aéroports |
| `weather:obs:v1:station:{source}:{id}` | heure de validité, humidité, altitude de la station | 600 s | 1 appel par station (3 Météo-France, 1 MeteoSwiss) |
| `weather:obs:v1:down:{source}` | marqueur de panne | 120 s | après un échec ou un délai dépassé |

- **Par check J0** : 2 lectures Redis (METAR de l'aéroport et station du bassin). Aucun appel
  externe si le cache est chaud. Hors fenêtre de 2 h, aucune lecture.
- **Sur cache froid** : au plus 2 appels en parallèle, avec un délai court (2 à 3 s) avant de
  retomber sur V1.
- **Plafond global** : au plus 5 appels externes par tranche de 10 min (1 AWC, 3 Météo-France,
  1 MeteoSwiss), soit au plus 720 par jour en continu, ou environ 420 entre 6 h et 20 h. Ce plafond
  ne dépend pas du nombre d'utilisateurs et reste très loin des 100 requêtes/min d'AWC.
- Le TTL de 10 min suit la cadence la plus rapide (MeteoSwiss, METAR toutes les 30 min). Pour
  Météo-France horaire, il fait 6 appels par heure pour une valeur qui ne change qu'une fois. On
  pourra l'aligner plus tard sur H+10 min si le quota l'exige.
- Un job planifié toutes les 10 min serait possible, mais il n'est pas nécessaire à ce volume. Le
  cache à la demande reprend le schéma du service météo existant.

## 6. Questions ouvertes pour Alexandre

1. **Compte Météo-France** : le créer (gratuit, nominatif, à ton nom), souscrire à DPObs, générer
   une clé, puis relever le quota dans « Mes API » et vérifier dans `/liste-stations` que
   38567002, 73051001 et 63098001 sont diffusées en temps réel. C'est la seule étape qui bloque.
2. **METAR sans contrat** : acceptes-tu AWC et IEM, sans SLA et avec la nuance d'origine des METAR
   (produits par Météo-France et MeteoSwiss, rediffusés par la NOAA) ? Alternative sans nuance :
   aucune source METAR française ouverte n'a été trouvée.
3. **Mentions obligatoires** : ajouter « Observations : Météo-France (Licence Ouverte 2.0),
   MétéoSuisse (CC BY 4.0), NOAA Aviation Weather Center » dans les mentions de l'app ou d'ops.
   Faut-il aussi afficher l'heure de l'observation dans l'app (« observé à 10 h 20 ») ? Cela
   couvrirait l'obligation de dater la mise à jour.
4. **Périmètre** : l'observation ne vaut que pour les sommets rattachés à un des 5 bassins. Faut-il
   la limiter aux 5 sommets du banc, ou définir une règle de rattachement (distance, altitude,
   même vallée), à mesurer avant de l'élargir ?
5. **Grenoble** : garder LFLS, éloigné du Grésivaudan mais mesuré sur le banc avec ce résultat, ou
   chercher un meilleur capteur de vallée ?
6. **Calendrier et affichage** : dans quelle story câbler la source, et l'app doit-elle montrer
   un badge « observé » distinct de la prévision ?

## Sources consultées

- AWC Data API : <https://aviationweather.gov/data/api/>
- Avertissement et licence NWS : <https://www.weather.gov/disclaimer>
- Politique de données unifiée de l'OMM : <https://wmo.int/wmo-unified-data-policy>
- IEM, avertissement : <https://mesonet.agron.iastate.edu/disclaimer.php> ; service ASOS :
  <https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?help>
- Météo-France DPObs, licence :
  <https://portail-api.meteofrance.fr/web/fr/DonneesPubliquesObservation/licence> ; fiche API :
  <https://portail-api.meteofrance.fr/web/fr/api/DonneesPubliquesObservation> ; FAQ :
  <https://portail-api.meteofrance.fr/web/fr/faq> ; CPU : <https://portail-api.meteofrance.fr/web/fr/cpu> ;
  documentation technique :
  <https://confluence-meteofrance.atlassian.net/wiki/spaces/OpenDataMeteoFrance/pages/853934243/API+Cibl+e+Obs+EN>
- MeteoSwiss, conditions d'utilisation : <https://opendatadocs.meteoswiss.ch/general/terms-of-use> ;
  stations automatiques : <https://opendatadocs.meteoswiss.ch/a-data-groundbased/a1-automatic-weather-stations>
- CheckWX, tarifs : <https://www.checkwxapi.com/pricing> ; conditions : <https://www.checkwxapi.com/terms>
- Infoclimat open data : <https://www.infoclimat.fr/opendata/>
- Conditions de l'API gratuite Open-Meteo, qui excluent les apps sous abonnement (raison de
  cette note) : <https://open-meteo.com/en/terms>
