# Commandes par sous-projet

Sorti de `CLAUDE.md` pour alléger le contexte chargé à chaque session. Ce fichier fait autorité sur son sujet.

## Commands

Toujours lancer depuis le submodule concerné. Les commandes existent dans les fichiers listés.

**Backend** (`cd backend`, venv activé avec `source .venv/bin/activate`) :

```bash
make help              # liste les commandes
make dev               # API + Postgres + Redis (Docker, hot reload) — ne jamais lancer uvicorn directement
make down / make logs  # arrêt / logs des containers
make install           # pip install requirements + requirements-dev
make validate          # ruff check + ruff format --check + mypy app/ + pytest --cov=app
make lint              # ruff check .
make format            # ruff format .
make typecheck         # mypy app/
make test              # pytest --cov=app
make migrate           # alembic upgrade head (PYTHONPATH=.) — en déploiement, lancé tout seul au démarrage du conteneur
make migration         # alembic revision --autogenerate (demande une description)
make seed              # sommets initiaux (app.db.seed)
make seed-test         # users de test freemium/pro/admin
make unseed-test       # supprime ces users
make clean-subscriptions
make reset-db          # DROP + recreate + seed — destructif, demande confirmation
```

Tests ciblés : `pytest tests/test_score.py` ou `pytest tests/features/test_quota_flow.py`.

**Mobile** (`cd mobile`) :

```bash
npm install
npx expo run:ios       # première fois ou après ajout de module natif (build natif + Metro)
npm start              # Metro seul, build déjà installé sur le simulateur
npm run lint           # expo lint (ESLint)
npx tsc --noEmit       # TypeScript
npm test               # jest --coverage (script déjà en coverage)
npm test -- <motif>    # tests ciblés, ex: npm test -- useScore
npm run build:check    # expo export --platform ios
npm run validate       # tsc + lint + test coverage + build:check — à passer avant commit
```

Ne pas utiliser Expo Go (modules natifs incompatibles).

**Ops** (`cd ops`, Node ≥ 22) :

```bash
npm install
npm run dev            # next dev
npm run lint           # eslint .
npm run typecheck      # tsc --noEmit
npm run format         # prettier --write . (format:check pour vérifier)
npm test               # vitest run
npm run test:coverage  # vitest run --coverage
npm run build          # next build
npm run test:e2e       # playwright test
npm run validate       # format:check + lint + typecheck + coverage + build + e2e — avant commit
```

Tests ciblés : `npx vitest run src/components/ThemeToggle.test.tsx`.
