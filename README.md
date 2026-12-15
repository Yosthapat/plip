# Plip

Plan a trip day by day, keep a shared photo diary with the people on it, and share any day as a postcard-style image.

- **Plan:** stops with times, per-day weather, distance and travel time between stops, Google Maps links.
- **Diary:** photos from every stop in one scrapbook, with reactions, pins and short "feelings" notes.
- **Share:** turn a day, or one place, into a 1080 × 1350 PNG.

Mobile first (375–430 px), centered at 480 px on larger screens.

> **Status:** M1 (scaffold), M2 (sign-in and trips), M3 (day plan) and M4 (weather) are done. See [`plan.md`](plan.md) for the milestones and what's next.

## Docs

| File | What's in it |
| --- | --- |
| [`plan.md`](plan.md) | Scope, data model, API, milestones and acceptance criteria |
| [`design.md`](design.md) | Design tokens, components, screens and interactions |
| [`CLAUDE.md`](CLAUDE.md) | Working rules and code conventions |

## Stack

| Layer | Choice |
| --- | --- |
| Frontend | Vue 3 + TypeScript (strict), Vite, Pinia, Vue Router |
| Backend | FastAPI, Python 3.12, SQLAlchemy 2 (async), Alembic, Pydantic v2 |
| Database | PostgreSQL 16 |
| Photos | S3-compatible storage: MinIO in dev, Cloudflare R2 in prod |
| Sign-in | Sign in with Google (Google Identity Services) |
| Hosting | Cloudflare (see [Deploy](#deploy)) |

No Docker. Everything runs on your machine.

## Prerequisites

- Python 3.12 and [PDM](https://pdm-project.org) (`pipx install pdm` or `uv tool install pdm`)
- Node.js 22+ and npm
- PostgreSQL 16, installed locally:
  - macOS: `brew install postgresql@16 && brew services start postgresql@16` (or Postgres.app)
  - Ubuntu/Debian: `sudo apt install postgresql-16`
  - Windows: the installer from postgresql.org

## Getting started

### 1. Create the databases

Create a `plip` role, a dev database and a test database:

```bash
psql -U postgres -c "CREATE ROLE plip LOGIN PASSWORD 'plip' CREATEDB;"
```

```bash
psql -U postgres -c "CREATE DATABASE plip OWNER plip;" -c "CREATE DATABASE plip_test OWNER plip;"
```

On Homebrew your superuser is usually your own login name, so leave out `-U postgres`.

### 2. Configure

One `.env` file at the repo root serves both `api/` and `web/`:

```bash
cp .env.example .env
```

The defaults work if you used the database names above.

### 3. Run the API

```bash
cd api
pdm install
pdm run alembic upgrade head
pdm run seed
pdm run dev
```

`pdm run seed` loads the sample Japan trip (8 days, 2 travelers). It's safe to run again; it replaces the sample trip.

The API is at http://localhost:8000. Check it with http://localhost:8000/api/v1/health, and see the interactive docs at http://localhost:8000/docs.

### 4. Run the web app

In a second terminal:

```bash
cd web
npm install
npm run dev
```

Open http://localhost:5173. The Vite dev server proxies `/api` to the API, so the browser only talks to one origin.

In dev the sign-in page has a **dev sign-in** form, so you don't need Google to try the app. Sign in as `you@example.com` or `ploy@example.com` to see the seeded Japan trip.

### 5. Sign in with Google (optional in dev)

1. Open [Google Cloud Console](https://console.cloud.google.com/) and create a project (free).
2. **APIs & Services → OAuth consent screen:** choose *External*, fill in the app name and your email, and add yourself as a test user.
3. **APIs & Services → Credentials → Create credentials → OAuth client ID:**
   - Application type: **Web application**
   - Authorized JavaScript origins: `http://localhost:5173`, plus your production URL later (for example `https://plip.pages.dev`)
   - No redirect URI is needed.
4. Copy the client ID into `.env`:

   ```bash
   GOOGLE_CLIENT_ID=1234567890-abc.apps.googleusercontent.com
   ```

5. Restart the API. The sign-in page now shows **Continue with Google**.

The browser gets an ID token from Google and sends it to `POST /api/v1/auth/google`. The API checks it against Google's public keys and sets an httpOnly session cookie. No client secret is needed.

## Commands

### Backend (`api/`)

| Command | What it does |
| --- | --- |
| `pdm run dev` | Start the API with auto-reload on port 8000 |
| `pdm run test` | Run all tests |
| `pdm run test -m u` | Unit tests only (no database, no network) |
| `pdm run test -m ii` | Integration tests (needs Postgres; uses `TEST_DATABASE_URL`) |
| `pdm run mypy` | Type-check in strict mode |
| `pdm run alembic upgrade head` | Apply migrations |
| `pdm run alembic revision --autogenerate -m "..."` | Create a migration from model changes |
| `pdm run seed` | Load the sample trip |

### Frontend (`web/`)

| Command | What it does |
| --- | --- |
| `npm run dev` | Start the dev server on port 5173 |
| `npm run typecheck` | `vue-tsc --noEmit` |
| `npm run build` | Typecheck and build to `web/dist` |
| `npm run preview` | Serve the production build locally |

## Project layout

```text
plip/
  .env.example          copy to .env (read by api/ and web/)
  plan.md  design.md  CLAUDE.md
  api/
    pyproject.toml      dependencies and pdm scripts
    alembic.ini
    app/
      main.py           FastAPI app and /api/v1 router
      config.py         settings from .env
      db.py             async engine, session, Base (id, created_at, updated_at)
      deps.py           shared FastAPI dependencies
      errors.py         error codes and the {"error": {...}} shape
      models.py         every table
      seed.py           sample trip
      trips/ days/ stops/ photos/ reactions/ feelings/ share/ auth/
                        one folder per domain: const, handler, service, router
    migrations/         Alembic
    tests/
      unit/             @pytest.mark.u
      integration/      @pytest.mark.ii
  web/
    src/
      api/              typed API clients
      types/            mirrors of the backend schemas
      styles/           tokens.css (design tokens) and base.css
      components/ui/    Icon, LogoMark, ...
      pages/
      router/
```

## Environment variables

See [`.env.example`](.env.example) for the full list with comments.

| Variable | Used by | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | API | Postgres connection (`postgresql+asyncpg://...`) |
| `SECRET_KEY` | API | Signs the session cookie. Must be random and 32+ characters outside dev; the API won't start otherwise. |
| `GOOGLE_CLIENT_ID` | API | OAuth client ID for Sign in with Google. Empty: only dev sign-in works. |
| `APP_ENV` | API | `dev` turns on dev sign-in and allows non-HTTPS cookies. Use `prod` when deployed. |
| `NOMINATIM_USER_AGENT` | API | Identifies Plip to Nominatim (place search) |
| `TEST_DATABASE_URL` | Tests | Database that the integration tests rebuild from the migrations |
| `CORS_ORIGINS` | API | Allowed browser origins (JSON list) |
| `S3_*` | API | Photo storage (from M5) |
| `API_PROXY_TARGET` | Web (dev) | Where Vite proxies `/api` |
| `VITE_API_BASE_URL` | Web (build) | API origin for production builds. Empty in dev. |

## Deploy

Every service below is on a **free plan**. Nothing here needs a paid subscription.

```text
browser ──> Cloudflare Pages (web app, *.pages.dev)
              └─ /api/*  Pages Function proxy ──> Render (FastAPI, free) ──> Neon (Postgres, free)
browser ──> Cloudflare R2 (photos, presigned URLs)
```

| Need | Service (free plan) | Limits to know |
| --- | --- | --- |
| Web app | Cloudflare Pages | Generous; free `*.pages.dev` domain |
| `/api` proxy | Cloudflare Pages Functions | 100,000 requests/day |
| API (FastAPI) | Render free web service | Sleeps after 15 min idle; the first request then takes about 1 min. 750 h/month. |
| Postgres | Neon free plan | 1 GB per project, scales to zero, no card needed |
| Photos | Cloudflare R2 | 10 GB storage, free egress. Cloudflare may ask for a payment method to enable R2. |
| Sign in with Google | Google Cloud OAuth client ID | Free, no limit that matters here |
| Weather, place search | Open-Meteo, Nominatim | Free, no sign-up or key. The API calls them and caches the results. |

Notes:

- **Why the proxy:** the API signs you in with an httpOnly cookie. If the web app (`pages.dev`) called the API (`onrender.com`) directly, the cookie would be third-party and browsers would drop it. The Pages Function serves `/api/*` from the web app's own origin.
- **Don't use Render's free Postgres:** it expires after 30 days. Use Neon.
- **No card for R2?** Use Supabase Storage instead (S3-compatible, 1 GB free) and point the `S3_*` variables at it.

The deploy setup itself isn't built yet. It's listed under "Later" in `plan.md`.

## License

See [`LICENSE`](LICENSE).
