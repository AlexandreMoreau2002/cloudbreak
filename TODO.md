# TODO — Cloudbreak

> Ce fichier est le **plan d'action à court terme**, dans l'ordre de traitement. Il ne contient pas l'historique des releases : git, `docs/versions.md` et `_bmad-output/implementation-artifacts/sprint-status.yaml` font foi.
>

## État de départ

- **1.0.0 / build 10** est publique sur l'App Store depuis le 2026-11-13.
- **1.0.1 / build 11** (groupe « Cloudbreak Premium », abonnements mensuel et annuel) est **approuvée par Apple**. Les achats fonctionnent (confirmation d'Alexandre le 2026-11-27).
- **1.0.2 / build 12** (`release/1.0.2`, commit `a1ee0f9`) est **publiée sur l’App Store** (2026-11-27, vérifiée sur la fiche publique) ; livrée dans `main` avec le tag `v1.0.2` ; la déclaration « Confidentialité de l'app » est publiée et à jour. Elle embarque Sentry et PostHog, le correctif du clavier OTP et celui de la suppression de compte. Elle ne contient **aucun correctif du paywall**.
- Backend en prod en **1.2.0**, ops en **1.2.2** (`main`).

## 0. PRIORITÉ — Fiabiliser le score (Epic 11)

Le score rate les vraies mers de nuages (0/100 sur les 8 observées en 30 jours) et favorise les sommets pris dans le nuage. Plan complet et stories 11.1 à 11.5 : [`docs/fiabilite-meteo/plan.md`](docs/fiabilite-meteo/plan.md). Plan figé, décisions D1 à D7 tranchées le 2026-12-07 : le score est soit la chance d'être au-dessus d'une couche qui couvre la vallée, soit 0 quand on voit le ciel ; pas de verdict « incertain » ; aucune compat avec les apps publiées ; formule en vallée (D5) autorisée. Fonctionnement et historique du score : [`docs/contexte/score-fonctionnement.md`](docs/contexte/score-fonctionnement.md) (V0 documentée en 11.0), à mettre à jour dans chaque story qui touche la formule (11.4 surtout).

1. 11.1 backend : plus de valeurs par défaut ni de sentinelle 5000, codes `none.clear_sky` / `none.overcast_summit`, cellule « indisponible » (technique, jamais un faux 0) si une donnée critique manque.
2. 11.2 mobile : nouveau contrat sans compat, soleil seulement sur `none.clear_sky`, cellule indisponible affichée en « — » discret sans aucun message (`cloud_base: null` = ciel dégagé, affiché normalement) (livré avec le backend 1.3.0).
3. 11.3 backend : profil de vallée (anneau de 8 points, niveaux bas).
4. 11.4 backend : émergence du sommet, formule en vallée et règle brouillard.
5. 11.5 : banc de recette sur cas observés avant toute campagne d'influence.

**État au 2026-12-08 : tout est en PR, rien n'est mergé.** Merge groupé avec la MEP, quand le mobile sera publiable : backend [#64](https://github.com/AlexandreMoreau2002/cloudbreak-backend/pull/64) (11.1) → [#65](https://github.com/AlexandreMoreau2002/cloudbreak-backend/pull/65) (11.3) → [#66](https://github.com/AlexandreMoreau2002/cloudbreak-backend/pull/66) (11.4) → [#68](https://github.com/AlexandreMoreau2002/cloudbreak-backend/pull/68) (11.5), empilées, à squasher dans cet ordre ; [#67](https://github.com/AlexandreMoreau2002/cloudbreak-backend/pull/67) (quota rendu sur 503/404) vers `develop` ; mobile [#73](https://github.com/AlexandreMoreau2002/cloudbreak-mobile/pull/73) (11.2). Docs du score V1 (`docs/contexte/score*.md`, `CLAUDE.md`) prêtes en local, à committer avec le merge.

Revue et audit sécurité de l'Epic (2026-12-08) : course du quota de #67 corrigée (un 503 provoqué rendait un sommet déjà servi, donc des checks illimités ; commit local, à pousser). Restes à trancher avant le merge :
- textes `low` : tous commencent par « Pas de nuages aujourd'hui », faux en V1 ; retirer `low.sunny_clear` ?
- texte de `none.overcast_summit` quand aucun niveau n'est saturé (cas du 5/12 12 h, cf. 11.5) ;
- 11.2 : heure et zone de vallée renvoyées par l'API mais pas affichées (à tracer en story ou à abandonner) ;
- `/score` et `/score/week` sans fenêtre de dates ni rate limit (antérieur à l'Epic) ; semaine entièrement indisponible = check consommé sans remboursement ;
- `inversion_delta_c` envoyé à 0.0 quand absent (`score.py`) ; vallée mémorisée 30 j jamais revalidée ; `.dockerignore` à vérifier (fixtures de 0,5 Mo dans l'image).

À fournir par Alex pour la 11.5 : étiqueter `backend/scripts/replay/cases.json` (webcams), lancer les captures des autres sommets, fixer le taux de mers ratées acceptable, trancher D6 (`meteofrance_seamless` n'a pas le niveau 975 hPa).

## 1. Suivi après publication de la 1.0.2

1. Compléter la recette PostHog sur un parcours App Store contrôlé : recherche, paywall, favoris et validation terrain (onboarding complet et choix d'un sommet reçus le 2026-11-27). État et liens : `docs/posthog-analytics/configuration-production-2026-11-27.md`. Séparer test/TestFlight/public avant toute conclusion produit ; revoir les filtres mobiles 1.0.2/build 12 à la prochaine version.
2. Préparer l'instrumentation du funnel complet : identité commune sans profils, score réellement vu/check intentionnel, résultats auth et cycle d'abonnement vérifiés. Détail : audit de code PostHog, sections 2 à 6. Laisser mûrir les cohortes J7/J30 ; N/A ne signifie pas 0%.
3. Vérifier la réception Sentry (backend et mobile).

## 2. Documentation de mise en production (à faire en parallèle)

1. Écrire une checklist réutilisable de post-MEP : app installée depuis le store, score, création de compte, paywall/achat, logs, crons, `/health` et critères de retour arrière.
2. Documenter le workflow dev → MEP, avec les schémas Mermaid : feature → `develop` → `release/X.Y.Z` → QA TestFlight → `main` → tag/GitHub Release → report vers `develop`, hotfix compris.
3. Les apps Dokploy prod backend et ops n'ont **pas de webhook** (déploiement par `application.deploy` après le merge dans `main`) : décider d'en ajouter ou non.

## 3. Préparer la 1.0.3 — fiabiliser le paywall

1. Reproduire avec les logs appareil (`idevicesyslog`) les problèmes d'achat et du bouton « Cloudbreak Pro » : crash/gel intermittent, mensuel qui reste en chargement et absence de feuille Apple.
2. Corriger le cycle d'achat : finir proprement une transaction refusée ou invalide, afficher une erreur actionnable et recharger l'abonnement/fermer le paywall dès que StoreKit confirme l'achat.
3. Corriger les régressions de compte : rejouer l'onboarding après suppression et masquer « Supprimer le compte » pour une session anonyme.
4. Uniformiser le nom **Premium** dans l'app, les traductions et les métadonnées App Store (ne plus afficher « Pro »).

## 4. Prochaines améliorations produit

1. Rendre la recherche de sommets tolérante aux fautes de frappe, accents et variantes proches, sans dégrader la pertinence.
2. Préparer les sommets saisis à la main avec une colonne `source` (`seed` ou `manual`), puis ajouter la tour Eiffel (environ 330 m, Paris).
3. Traduire « Oui » / « Non », écrits en dur dans `ConditionsSection.tsx` et `ScoreDetails.tsx` (visibles en anglais).

## 5. Ops console (alertes, versions, KPIs, admin)

Chantier cadré en **Epic 10** (`_bmad-output/planning-artifacts/epics.md`, entrées `10-*` dans `sprint-status.yaml`) ; besoins et décisions dans `docs/ops-dashboard-besoins.md`. Le détail et les prérequis par story sont dans `TODO.ops.md`. Ordre : 10.2 `/version` → 10.1 alertes → 10.3 backend admin lecture seule → 10.4 dashboard v0 → 10.5 (v1) recherche email et offrir Premium.

## 6. Android — Play Store (visé 2027, pas commencé)

Constats, bugs du premier build et ordre conseillé : `docs/android-play-store/note.md`. Échéance Google à connaître : statut commerçant à déclarer avant le **2027-02-01** (à revérifier).

## Notes à conserver

- Le premier groupe d'abonnements Apple devait être envoyé avec une nouvelle version : c'est la raison de la 1.0.1.
- Licence Open-Meteo mise de côté par Alexandre le 2026-11-27 (l'API gratuite exclut les apps avec abonnement, [conditions](https://open-meteo.com/en/terms) ; crédit CC BY 4.0 dans les CGU seulement).
- Doublons « 2 » dans `ops` (copies créées par Finder/iCloud) : 5 fichiers non suivis, identiques aux originaux, supprimés le 2026-12-07 (`admin/unavailable/page 2.tsx` et son test, `e2e/fake-supabase 2.mjs`, `e2e/session.spec 2.ts`, `http/ops-session 2.http`). Surveiller leur réapparition (`git status` dans `ops`) ; `coverage/` en contient aussi, sans conséquence car ignoré par git.
- Les sujets post-MVP (receipts Expo, alerte régionale, message hors-saison, growth) restent hors de ce plan court terme.
