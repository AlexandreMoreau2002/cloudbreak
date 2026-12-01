# Modèle de données, API et variables d'environnement

Sorti de `CLAUDE.md` pour alléger le contexte chargé à chaque session. Ce fichier fait autorité sur son sujet.

## Data model & API

Tables (`backend/app/models/`) : `users` (PK `supabase_user_id`, `email` (copie du claim JWT, jamais exposée ni loggée), `display_name` (nom d'usage, 24 car. max, nullable, jamais loggé), `push_token` (jeton Expo, index unique partiel, jamais loggé) + `push_token_valid`, `locale` (fr|en), `survey_*`, `newsletter_opt_in`, `notif_favorites/regional/terrain`) · `peaks` (name, slug, lat, lng, altitude) · `predictions` (écrite à chaque `GET /api/v1/score`, best-effort) · `subscriptions` (plan, status, expires_at) · `terrain_validations` (`photo_url` toujours null pour l'instant) · `user_favorites` · `apple_subscription_events`. Pas de table `events`.

Endpoints (préfixe `/api/v1`, source : `backend/app/api/v1/endpoints/`) :

```
GET    /api/v1/score?peak_id=&date=&hour=
GET    /api/v1/peaks/search?q=
GET    /api/v1/peaks/{slug}
GET    /api/v1/user/favorites            POST /api/v1/user/favorites
DELETE /api/v1/user/favorites/{peak_id}
POST   /api/v1/validations
GET    /api/v1/user/me                   POST /api/v1/user/provision
PATCH  /api/v1/user/survey               PATCH /api/v1/user/preferences
PATCH  /api/v1/user/display-name
PATCH  /api/v1/user/notifications        DELETE /api/v1/user
GET    /api/v1/user/subscription         POST /api/v1/user/subscription/verify
POST   /api/v1/webhooks/...              # webhooks Apple (subscription.py)
GET    /health
```

- `POST` / `DELETE /api/v1/user/push-token` : enregistre / retire le jeton Expo (+ `locale`). `POST /internal/notifications/run-favorites` : alertes favoris Premium, header `X-Cron-Secret` (`INTERNAL_CRON_SECRET`, 503 si absent ou < 32 car.), appelé chaque soir par un cron du VPS (`docs/infra-serveur.md` §8quater).
- Endpoints protégés par JWT ; `/health` est public. `provision`, `survey`, `preferences` et `display-name` exigent un compte permanent (pas anonyme).

## Environment variables

Source de vérité : `backend/app/core/config.py` et `backend/.env.example` (le `.env` réel n'est jamais versionné). Principales : `DATABASE_URL`, `REDIS_URL`, `SUPABASE_URL`, `SUPABASE_KEY`, `SUPABASE_PUBLISHABLE_KEY`, `SUPABASE_JWT_JWKS`, `SUPABASE_SERVICE_ROLE_KEY`, `POSTHOG_API_KEY`, `EXPO_ACCESS_TOKEN`, et les `APPLE_*` (bundle, environnement Sandbox/Production, clés App Store).
Côté mobile : `EXPO_PUBLIC_DEBUG`, `EXPO_PUBLIC_MOCK_API`, `EXPO_PUBLIC_DEV_TOOLS`, `EXPO_PUBLIC_SUPPORT_EMAIL`.
