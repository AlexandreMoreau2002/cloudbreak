# Protocole de vérification du score (Epic 12)

Ce document fait autorité sur la vérification régulière du score. Le skill `verifier-score` l'exécute pas à pas.

## But

Mesurer le score en continu contre ce qui s'est réellement passé, sans tricher. On veut savoir :
- quand le score atteint la porte de MEP : au moins 75 % des mers détectées et 85 % d'annonces justes, pour chaque horizon (J0, J+1, J+2) ;
- ce qui le fait rater, c'est-à-dire quelle porte de la chaîne V1 bloque.

Le banc et ses règles sont décrits dans `backend/docs/story-12-0-banc-verite.md`.

## Rythme

| Quand | Quoi | Durée |
|---|---|---|
| Chaque matin, vers 7 h | capture de la prévision du jour (étape 1) | environ 5 min |
| Lundi et jeudi, vers 13 h | passage complet (étapes 1 à 7) | environ 30 min |

La capture du matin est la seule étape qu'on ne peut pas rattraper. Une prévision ne se rejoue pas après coup : un jour sans capture est perdu pour J+1 et J+2.

**Planification**, validée par Alex le 2026-12-09 : deux tâches planifiées locales de l'app Claude, sur le Mac d'Alex.

| Tâche | Quand | Rôle |
|---|---|---|
| `cloudbreak-capture-matin` | chaque jour vers 7 h | étape 1 seule |
| `cloudbreak-passage-verification` | lundi et jeudi à 13 h | étapes 1 à 7 |

Le Mac doit être allumé et l'app ouverte à ces heures. Une tâche manquée part au lancement suivant de l'app : une capture faite après 7 h reste valable pour la journée, mais pas le lendemain.

**Autorisation permanente**, donnée par Alex le 2026-12-09 : pour ce protocole seulement, télécharger les images webcam Skaping des bassins qui ont une `webcam_url`, en plus des appels de `capture_forecast.py` et de `fetch_truth.py`. Tout autre téléchargement demande son accord.

## Passage complet

Toutes les commandes se lancent depuis `backend/`, avec `source .venv/bin/activate && export PYTHONPATH=.:scripts` dans la même commande. Sous zsh, une liste de sommets rangée dans une variable n'est pas découpée en mots : écrire les slugs en toutes lettres.

1. **Capture du jour**
   ```bash
   python scripts/capture_forecast.py --peak moucherotte belvedere-du-revard cret-de-chatillon la-dole puy-de-dome
   ```
   Le script saute les sommets déjà capturés ce jour-là. Il compte un appel Open-Meteo par sommet, avec 70 s entre deux appels. En cas d'échec, on peut le relancer le jour même.

2. **Étiquettes webcam, en aveugle**
   - Cible : chaque jour écoulé depuis le dernier passage, pour chaque bassin qui a une `webcam_url` dans `scripts/replay/basins.json` (Grenoble/Moucherotte, Chambéry/Revard), à 9 h, 12 h et 15 h.
   - Ouvrir l'image et choisir son étiquette **avant** de regarder le score ou la vérité automatique de ce créneau.
   - Étiquettes possibles :
     - `sea_visible_from_summit` : mer de nuages vue d'en haut ;
     - `summit_in_cloud` : la caméra est dans le nuage ;
     - `clear` : la vallée est visible, sans couche ;
     - `uncertain` : nuit, image absente, givre, ou cas qu'on ne peut pas trancher.
   - Ajouter une ligne par créneau dans `docs/fiabilite-meteo/suivi/cas.csv` : `source=webcam`, `reference=<URL de l'image>`, `auteur=claude-<AAAA-MM-JJ>`, `revu_alex` vide, avec une note courte si le cas est limite.
   - Ne garder aucune image dans le repo : seuls l'étiquette et l'URL sont conservées.

3. **Observations**
   ```bash
   python scripts/fetch_truth.py --start <premier jour du mois précédent> --end <hier>
   ```
   Le script retélécharge les périodes encore ouvertes et saute celles qui sont closes. Il sort en code 1 si un téléchargement échoue : le noter dans le compte rendu.

4. **Calibrage**
   ```bash
   python scripts/replay_score.py truth-check
   ```
   La vérité automatique n'est valable que si son accord avec la webcam atteint au moins 90 % en gardant au moins la moitié des cas. Si ce n'est plus le cas, le noter. Ne pas toucher aux seuils de `basins.json` pendant un passage : un changement de seuil se décide avec Alex et se règle sur le jeu de réglage uniquement.

5. **Mesure**
   ```bash
   python scripts/replay_score.py truth --datasets direct
   python scripts/replay_score.py truth --datasets reglage validation
   ```
   Pour V1, relever :
   - mers détectées et annonces justes, par horizon et par bassin ;
   - effectifs (combien de mers sûres) ;
   - mers ratées, avec la porte qui a bloqué.

   Le seuil ne se lit que sur `direct`, et seulement sur les prévisions capturées le jour même. Repère proposé : ne pas conclure sur un horizon qui compte moins de 20 mers sûres.

6. **Compte rendu** dans `docs/fiabilite-meteo/suivi/comptes-rendus/<AAAA-MM-JJ>.md`, en 40 lignes au plus :
   - tableau des chiffres V1 sur le direct (par horizon) et sur réglage + validation ;
   - évolution depuis le dernier compte rendu ;
   - trois cas marquants (mer ratée ou fausse alerte), avec la porte en cause ;
   - incidents (capture manquée, téléchargement en échec, calibrage hors seuil) ;
   - étiquettes à faire revoir par Alex : environ 10 % des nouvelles, tirées au hasard, avec leur URL.

7. **Commit** à la racine (`cas.csv` et le compte rendu), directement sur `main`, en Conventional Commits, sans `Co-Authored-By`. Le push attend l'accord d'Alex.

## Interdits

- Regarder le score ou la vérité automatique avant d'étiqueter une image.
- Ouvrir le jeu de test (`--datasets test`). Il s'ouvre une seule fois par version, à la recette (story 12.7), avec `--final --version`, et chaque ouverture est tracée dans `usage-jeu-test.csv`.
- Supprimer ou réécrire un fichier de `backend/data/bench/forecast/` : on ne peut pas le recréer.
- Changer la formule, les seuils ou les jeux de dates pendant un passage.
- Faire plus d'un appel Open-Meteo par sommet, ou espacer deux appels de moins de 70 s.
- Pousser, merger ou ouvrir une PR sans l'accord d'Alex.

## Revue par Alex

Alex revoit les étiquettes tirées au hasard et remplit `revu_alex` (`ok`, ou l'étiquette corrigée). Si plus d'une étiquette revue sur dix est corrigée, l'étiquetage par Claude est suspendu jusqu'à ce que la consigne de l'étape 2 soit précisée.
