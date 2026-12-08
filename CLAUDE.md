# CLAUDE.md

Contexte projet pour Claude Code et Codex dans le repo racine Cloudbreak. Les règles génériques (orchestration, reviews, gestion des échecs) viennent du setup global et ne sont pas répétées ici. Les règles fines de chaque sous-projet sont dans `mobile/CLAUDE.md`, `backend/CLAUDE.md` et `ops/CLAUDE.md` (lus automatiquement quand on travaille dans ce dossier). `AGENTS.md` est le résumé Codex : ce fichier fait autorité en cas de divergence.

## Suivi de chantier

- `TODO.md` (racine) : **tableau de bord court, sans historique** — features urgentes, fixes à faire, notes produit avant la release, tableau des features restantes, et le détail de ce qu'il reste à valider (ex. story 4.3). **Lire en début de session ; mettre à jour en retirant ce qui est fait** (l'historique vit dans git, `sprint-status.yaml` et `docs/versions.md`). Ne jamais y ajouter de journal de PR, de récit d'incident ni de section « Mergé ».
- `docs/versions.md` : référence des versions déployées (dernier commit par submodule, versions clés, migrations, environnements). À mettre à jour à chaque ref de submodule bumpée sur `develop`, changement de dépendance majeure, nouvelle migration Alembic ou nouvel environnement serveur.
- **Carte de roadmap (suivi fonctionnel visuel)** : `docs/roadmap/roadmap.json`. **Claude la met à jour tout seul** à chaque story ou feature mergée sur `develop`, soumission ou décision Apple, merge `release → main` / MEP, nouvelle version planifiée ou réordonnée. Lire la procédure avant : `docs/contexte/suivi-roadmap.md`.
- **Variables d'environnement d'ops** : `docs/ops-variables-env.md` (rôle, secret ou non, où la trouver, état par environnement : local, `dev-ops`, prod). **Claude le met à jour tout seul**, dans la même session, dès qu'une variable est ajoutée, renommée, retirée ou posée sur un serveur (en plus de `ops/.env.example`). Aucune valeur secrète dedans.
- Idées de features : les ajouter dans `_bmad-output/planning-artifacts/prd.md` (section V2 ou Vision), sans les détailler.

## Project Overview

Application iOS **Cloudbreak** : estime la probabilité d'une mer de nuage visible depuis un sommet donné, à une date et une heure précises. Le score tourne **côté serveur uniquement** (modifiable sans mise à jour de l'app). MVP cible : v1.0.0.

Architecture :

```
App mobile (Expo SDK 57 / React Native 0.86)
  ↓ HTTPS REST — Authorization: Bearer {jwt Supabase}
Backend FastAPI (Gunicorn + Uvicorn workers)
  ↓ app/core/dependencies.py : JWT validé localement + quota Redis
  ↓ app/domain/score*.py : algorithme heuristique (fonctions pures)
  ↓ app/services/weather.py → cache Redis (TTL 30 min) → WeatherProvider
  ↓ PostgreSQL 16
```

## Tech Stack

Vérifié dans les fichiers de dépendances.

| Zone | Technologies |
|------|--------------|
| Mobile (`mobile/`) | Expo SDK ~57.0 · React Native 0.86.3 · React 19.2 · Expo Router ~57 · TypeScript ~6.0 · Jest 29 + jest-expo + @testing-library/react-native · ESLint 9 (eslint-config-expo) · `react-native-iap` (StoreKit) · `@supabase/supabase-js` · `i18n-js` · AsyncStorage + expo-secure-store |
| Backend (`backend/`) | Python 3.12 · FastAPI 0.115.0 · Uvicorn/Gunicorn · SQLAlchemy 2.0 (asyncpg) · Alembic 1.14 · Pydantic 2.10 · redis-py 5.2 · httpx · python-jose · app-store-server-library · pytest 8 + pytest-cov · Ruff 0.8 · mypy 1.13 (strict) |
| Ops (`ops/`) | Next.js 16.2 (App Router) · React 19.2 · next-intl 4 · TypeScript 5 · Vitest 4 + Testing Library · Playwright · ESLint 9 · Prettier 3 |
| Infra | PostgreSQL 16 et Redis 7 (Docker, `backend/docker-compose.dev.yml`) · Dokploy sur VPS OVH (prod/dev, Traefik, webhook GitHub → redeploy) |
| Services externes | Supabase (auth) · Open-Meteo (`OpenMeteoProvider`, sans clé) · Apple StoreKit 2 (pas Stripe) |

Points à ne pas inventer :
- **Météo-France** est prévu comme provider secondaire mais **n'est pas implémenté** : seul `backend/app/services/weather_providers/open_meteo.py` existe.
- **PostHog** : SDKs filtrés implémentés. Projet Cloudbreak Production (353557, UE) et réception mobile 1.0.2/build 12 + événements backend vérifiés le 2026-11-27 ; dashboard de six analyses créé. Test/TestFlight/public non séparés et identités mobile/backend distinctes. Voir `docs/analytics-posthog.md` et `docs/posthog-analytics/configuration-production-2026-11-27.md`.

## Project Structure

Repo racine = coordination des submodules + docs de planification. Le repo racine n'a pas de code applicatif.

| Chemin | Rôle |
|--------|------|
| `mobile/` (submodule) | App Expo. `src/app/` routes Expo Router (`(tabs)/`, `onboarding`, `paywall`) · `src/components/` · `src/hooks/` (plat, sauf `onboarding/`) · `src/contexts/` (Auth, Subscription, Paywall, Onboarding, Theme, Language…) · `src/services/api/` (clients REST par domaine) · `src/services/fetchService.ts` (`apiFetch<T>()`) · `src/services/mockData/` · `src/locales/` (fr/en) · `src/constants/devConfig.ts` (flags DEBUG, MOCK_API) · `src/__tests__/features/` · `ios/` (natif) |
| `backend/` (submodule) | API FastAPI. `app/main.py` (enregistrement des routers) · `app/api/v1/endpoints/` (routes minces) · `app/domain/` (règles pures : `score.py`, `score_components.py`, `score_context.py`, `cloud_layer.py`, `valley_profile.py`, `weather_types.py` — dont le protocole `WeatherProvider`) · `app/services/` (quota, rate_limit, weather + providers, subscription, apple_store, user, analytics) · `app/core/` (config, dependencies, security, errors) · `app/models/` · `app/schemas/` · `app/db/` (session, seeds, `peaks_data.json`) · `alembic/` · `tests/` (+ `tests/features/`) · `http/` (fichiers REST Client) · `docs/` |
| `ops/` (submodule) | Next.js : pages légales CGU/Privacy (conformité App Store). `app/[locale]/` · `src/content/` (contenu légal en objets TS) · `src/components/` · `messages/` (i18n) · `e2e/` (Playwright) |
| `docs/` (racine) | Docs transverses : `infra-serveur.md` (référence serveur, sans secrets), `environnements.md`, `versions.md`, `sources-et-outils.md`, `analytics-posthog.md`, `story-*` |
| `_bmad-output/` | Planning : `planning-artifacts/` (prd.md, epics.md), `implementation-artifacts/sprint-status.yaml` |
| `_bmad/` | Config BMAD, **non versionnée** |

Docs par submodule : `backend/docs/` (story-*, `product-audit.md`, `security.md`) et `mobile/docs/` (story-*, `security.md`). Il n'y a **pas** de `docs/security.md` ni de `docs/product-audit.md` à la racine.

## Commands

Détail : `docs/contexte/commandes.md`. Toujours lancer depuis le sous-projet concerné. Backend : `make dev` (jamais uvicorn directement), `make validate` avant commit. Mobile et ops : `npm run validate`. Ne pas utiliser Expo Go.

## Development Rules

**Imports** (les trois sous-projets) : ordre en escalier — lignes du plus court au plus long, bibliothèques externes avant internes. Alias `@/` obligatoire pour tout import qui remonte de dossier (jamais de `../../`).

**Backend (Python)**
- `logger.info/debug/error` et jamais `print()`. Logs structurés : `logger.info("event", extra={...})`.
- SQLAlchemy ORM uniquement, pas de SQL brut. Secrets uniquement via `app/core/config.py` (variables d'env).
- Routes minces : la logique métier pure va dans `app/domain/`, les I/O dans `app/services/`.
- Réponses directes (pas de wrapper `{"status": "ok", "data": …}`). Erreurs : `{"detail": "...", "code": "ERROR_CODE"}`.
- Clés Redis préfixées (`weather:*`, `quota:*`, `cache:*`, `notif:*`). Dates en ISO 8601 UTC.
- Ruff : ligne max 100, règles E/F/I/UP. mypy strict : convertir explicitement les `Column[str]` SQLAlchemy avec `str()` dans les schémas Pydantic.

**Mobile (TypeScript / React Native)**
- Appels réseau et `try/catch` uniquement dans les hooks, jamais dans les composants.
- Toute donnée asynchrone passe par `AsyncState<T>` (idle | loading | success | error).
- États loading/error/empty : composants unifiés (`AsyncStateView`, `ErrorState`, `EmptyState`, `LoadingSpinner`, skeletons) — jamais de états inline. Détail dans `mobile/CLAUDE.md`.
- Strings UI via `i18n.t('clé')`, clés ajoutées dans `src/locales/fr.ts` **et** `en.ts`.
- Données sensibles dans `expo-secure-store`, jamais dans AsyncStorage. Vérifier le cache offline avant tout appel réseau.
- Hooks `src/hooks/` à plat ; sous-dossier par domaine seulement pour un parcours isolé de 3+ hooks (`onboarding/`).

**Ops**
- Aucune string en dur dans les composants : `useTranslations()` + `messages/fr.json`.
- Contenu légal en objets TS structurés (`src/content/*.ts`), jamais de HTML brut dans un composant.
- Config d'environnement via `.env` + `.env.example`, jamais en dur.

**Debug**
- Backend : `logger.debug` aux points clés (entrée/sortie de `calculate_score()` avec composantes, résultat du hard gate, cache hit/miss Redis, réponse brute Open-Meteo). **Le niveau est figé à `INFO`** par `logging.basicConfig(level=logging.INFO)` dans `backend/app/main.py` : il n'existe pas de variable `LOG_LEVEL`. Pour diagnostiquer, passer temporairement ce niveau à `DEBUG` localement, sans le committer.
- Mobile : `DEBUG` (`src/constants/devConfig.ts`) = `__DEV__` **et** `EXPO_PUBLIC_DEBUG=true`. Mocks : `EXPO_PUBLIC_MOCK_API=true` (forcer les 3 verdicts sans attendre la météo réelle).

**Tests**
- Un fichier de test par fichier source. Backend : `backend/tests/test_<module>.py` (ex. `app/domain/score.py` → `tests/test_score.py`) et flux HTTP complets dans `tests/features/`. Mobile et ops : `Fichier.test.ts(x)` co-localisé ; flux dans `mobile/src/__tests__/features/`, e2e ops dans `ops/e2e/`.
- À tester obligatoirement : algo score (cas limites, seuils, inversion, hard gate), quota freemium Redis, validation JWT (valide/expiré/invalide), cache offline mobile, composants critiques (ScoreCard, PaywallScreen), hooks réseau.
- Objectif de couverture 100 % sur le code métier : c'est une **convention, non imposée** par la config (ni `fail_under` dans `pyproject.toml`, ni `coverageThreshold` dans Jest).
- Nouveau endpoint backend : requêtes ajoutées dans `backend/http/<domaine>.http` (nominal, sans `Authorization` → 403, payload invalide → 422, cas métier).
- Toute migration doit passer sur une **base vide** (`alembic upgrade head`) : en local `create_all` (via `make seed-test`) peut masquer une table jamais créée par Alembic (incident `subscriptions`, 2026-10-05).
- Note : `HTTPBearer` renvoie **403** (pas 401) quand `Authorization` est absent — nommer les tests en conséquence.

## Architecture Constraints

- **Score = serveur uniquement.** Ne pas déplacer la logique d'estimation dans l'app. La formule vit dans `backend/app/domain/`.
- **Météo via l'interface `WeatherProvider`** (`app/domain/weather_types.py`). Les endpoints n'appellent jamais Open-Meteo directement ; un nouveau provider implémente le protocole.
- **Deux caches distincts** : cache Redis serveur (météo TTL 30 min, vallée 30 jours, quota freemium) et cache offline mobile (AsyncStorage, TTL 3 h, `mobile/src/hooks/useWeekData.ts`). Ne pas confondre ni fusionner.
- **Auth** : JWT Supabase validé localement (`app/core/security.py`, `app/core/dependencies.py`). Ne pas ajouter d'appel Supabase par requête.
- **Mobile** : réutiliser les contextes existants (`src/contexts/`) et les composants d'état partagés ; pas de nouvelle lib de state global.
- **Paiement = StoreKit 2** (`react-native-iap` côté app, `app-store-server-library` côté backend). Pas de Stripe, pas de `STRIPE_SECRET_KEY`.
- **Frontières** : le mobile ne parle qu'à l'API REST, jamais à la DB ni à Redis.
- **Freemium** : Free = 1 check/jour ; Premium = illimité (mensuel **4,99 €** ou annuel **44,99 €**, essai 7 jours, toujours `plan: "premium"` en DB, pas de plan « Pro »). Ces prix sont ceux d'App Store Connect : ne jamais utiliser 5 € / 45 € / 49,99 €. Premium actif ⇔ `status ∈ {trial, active}` ET `expires_at` futur (`backend/app/domain/entitlement.py`). Pas de publicité.

### Algorithme de score (`backend/app/domain/`)

**Avant de toucher au score, lire `docs/contexte/score.md`** (conditions bloquantes, pondérations, caps, verdicts).

Toute modification de la formule ou des seuils = changement métier : demander confirmation avant de coder, et couvrir chaque cas limite dans `tests/test_score*.py`.

## Data model & API

Avant de modifier un modèle, un endpoint ou une variable d'environnement, lire `docs/contexte/api-et-donnees.md`. Tables dans `backend/app/models/`, routes dans `backend/app/api/v1/endpoints/` (préfixe `/api/v1`), variables dans `backend/app/core/config.py` et `backend/.env.example`.

## Validation

Matrice selon le type de changement :

| Changement | Validation minimale |
|-----------|---------------------|
| Mobile — composant visuel sans logique | `npx tsc --noEmit && npm run lint` |
| Mobile — hook, service, contexte, logique | `npm test -- <motif>` + `npx tsc --noEmit` |
| Mobile — transversal ou avant commit | `npm run validate` |
| Backend — logique métier (`app/domain/`) | `pytest tests/test_score*.py` + `make typecheck` |
| Backend — endpoint / API | tests `test_api_<x>.py` + `tests/features/` concernés + entrée dans `backend/http/` ; `make validate` avant commit |
| Backend — modèle / DB | `make migration` (relire le fichier généré) → `make migrate` → tests `test_models_*` et `test_migration_*` |
| Ops — page, composant, contenu | `npm run lint && npm run typecheck && npm test` ; `npm run test:e2e` si la navigation change |
| Avant commit / PR | `make validate` (backend), `npm run validate` (mobile et ops) |

Après chaque tâche, lancer les tests sans attendre qu'on le demande, corriger les échecs avant de répondre, et fournir les instructions de test manuel (requêtes `.http`, curl, ou étapes simulateur).

## Codex Guidance

- **Donner à Codex** : le `CLAUDE.md` du submodule concerné, les fichiers cibles, le critère d'acceptation (AC ou comportement attendu) et la commande de validation à lancer. Ne pas lui redonner l'architecture entière.
- **Commandes à lancer après modification** : voir la matrice ci-dessus. Ne jamais considérer une tâche terminée sans que la commande de validation passe.
- **Zones à ne pas modifier sans contexte explicite** :
  - `backend/app/domain/score*.py` (formule validée, changement métier) ;
  - `backend/alembic/versions/` (migrations déjà appliquées : on en ajoute une, on n'édite pas l'ancienne) ;
  - `backend/app/db/peaks_data.json` (données générées ; ne pas régénérer en boucle, rate-limit Open-Meteo) ;
  - `mobile/ios/` (projet natif) ;
  - `.env` et tout secret (gitignored, ne jamais recopier une valeur).
- **Dossiers générés/ignorés** : `mobile/node_modules/`, `mobile/dist/`, `mobile/coverage/`, `ops/coverage/`, `ops/test-results/`, `ops/node_modules/`, `backend/.venv/`, `.code-review-graph/`, `.agents/`, `_bmad/`, `docs/superpowers/`.
- **Tests à privilégier** : le test co-localisé du fichier modifié, puis la suite du domaine (`test_score*.py` pour l'algo, `tests/features/` pour les flux).
- **Git** : dans les submodules, ne jamais committer sur `develop` ni `main` (toujours via PR) ; **le repo racine fait exception : commit direct sur `main`, sans PR** ; ne pas ajouter de `Co-Authored-By`.

## Git Workflow

- **Submodules** (`mobile`, `backend`, `ops`) : Git Flow. `main` = production, `develop` = branche par défaut et cible de toutes les PRs, `feature/<nom-story>` = une story par branche (partie de `develop`). `release/1.0.0` pour la préparation App Store.
- **Repo racine** : `main` uniquement, pas de code applicatif.
- Commit **dans le submodule d'abord**, puis bump de la ref dans le repo racine (`chore: update <submodule> ref`).
- Messages en Conventional Commits, impératifs (`feat:`, `fix:`, `chore:`, `docs:`, `style:`).
- **Pas de `Co-Authored-By`** dans les commits, tous repos.
- PRs de feature / fix : **squash merge** vers `develop` (ou vers `release/X.Y.Z` pour un correctif de release), avec `make validate` / `npm run validate` verts. Le squash vaut **uniquement** pour ces PRs : jamais pour `release → main` ni pour le report vers `develop` (voir « Releases »).
- Plans et specs superpowers : `docs/superpowers/`, jamais committés.

### Releases, stories, reviews

**Lire `docs/contexte/git-releases.md` avant** toute release, hotfix, début ou clôture de story, ou review après story.

- Ne jamais taguer ni merger dans `main` sans accord explicite d'Alexandre.

## Code-review-graph

Un graphe de connaissance du code est configuré (`.mcp.json`, `.codex/config.toml`, hooks `PostToolUse` / `SessionStart`). Avant de lire ou grepper, utiliser `semantic_search_nodes` / `query_graph` ; pour une review, `detect_changes` puis `get_review_context`. `get_impact_radius` pour le rayon d'impact d'une modif. `CRG_RECURSE_SUBMODULES=1` est nécessaire pour inclure les submodules. Rebuild manuel si le graphe est vide : `CRG_RECURSE_SUBMODULES=1 code-review-graph build`.

Notes d'avant la version 1.0.0 (deep link, Supabase, points restés ouverts) : `docs/contexte/avant-release.md`.

## Mode auto-amélioration

Chaque erreur répétée ou piège non évident (configuration, outil, comportement d'une lib) est consignée dans la mémoire projet de Claude pour ne pas se reproduire. Format : `## Erreurs connues` → `- [outil] description → solution`.
