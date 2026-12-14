# CLAUDE.md — Plip

Plip is a mobile-first web app that combines a day-by-day **trip planner** and a **shared photo diary** for the people on the trip. Each day can be shared as an image.

Read these two files before you write any code:

- `plan.md`: scope, data model, API, repo layout, milestones and acceptance criteria
- `design.md`: design tokens, components, screens and interactions

If the code and these docs disagree, the docs win. If the docs are unclear, ask instead of guessing.

## How to work

- Build **one milestone at a time**, in the order given in `plan.md` (M1 → M6).
- Don't start the next milestone until the current one meets all of these:
  - every acceptance checkbox in `plan.md` passes
  - `pytest` passes
  - `mypy` reports no errors
  - `vue-tsc` reports no errors
- When a milestone is done:
  1. Tick its boxes in `plan.md`.
  2. Make one commit, `feat(M<n>): <summary>`.
  3. Stop and report what you built and anything you deferred.
- Keep each change scoped to its milestone. Don't refactor unrelated code.
- Never commit secrets. `.env` (one file at the repo root, read by both `api/` and `web/`) is git-ignored; keep `.env.example` up to date.
- Don't use Docker. Everything runs locally.

## Stack

| Layer | Choice |
| --- | --- |
| Frontend | Vue 3 (`<script setup lang="ts">`), TypeScript strict, Vite, Pinia, Vue Router. No UI component library. |
| Backend | FastAPI, Python 3.12, SQLAlchemy 2 (async), Alembic, Pydantic v2, pydantic-settings |
| Database | PostgreSQL 16 |
| Storage | S3-compatible: MinIO in dev, Cloudflare R2 in prod |
| Packages | PDM (backend), npm (frontend) |
| Dev env | Local, no Docker: Postgres 16 installed natively, `pdm run dev` and `npm run dev`. See `README.md`. |
| Hosting | Cloudflare (Pages for the web app, R2 for photos). Where the API and Postgres run is still open; see "Later" in `plan.md`. |

## Commands

```bash
# backend (api/)
pdm install
pdm run dev              # uvicorn app.main:app --reload
pdm run test -m u        # unit tests
pdm run test -m ii       # integration tests (needs postgres)
pdm run mypy
pdm run alembic upgrade head
pdm run seed             # load the Japan sample trip

# frontend (web/)
npm install
npm run dev
npm run typecheck        # vue-tsc --noEmit
npm run build
```

Add these scripts to `pyproject.toml` and `package.json` in M1 if they don't exist yet.

## Backend conventions

- Use modern syntax: `str | None`, `list[str]`, `dict[str, int]`. Never `Optional` or `List`.
- Each domain module (`trips/`, `days/`, `stops/`, …) uses the same files:
  - `const.py`: enums and constants
  - `handler.py`: Pydantic request/response schemas
  - `service.py`: business logic, no FastAPI imports
  - `router.py`: thin HTTP layer
  - `generator.py`: calls to external APIs (only where needed)
- Run mypy in strict mode. Type every function and return value.
- Errors always use this shape: `{"error": {"code": "not_member", "message": "..."}}`. Define the codes as an enum in `app/errors.py`.
- Every trip-scoped route depends on `require_member`. Viewers are read-only and get 403 `read_only` on writes.
- External calls go through `httpx.AsyncClient` with a timeout of 10 s. Tests mock them with `respx`.
- Tests:
  - Unit tests are marked `@pytest.mark.u`: no DB, no network.
  - Integration tests are marked `@pytest.mark.ii`: real Postgres, mocked HTTP.

## Frontend conventions

- Design tokens live in `src/styles/tokens.css` as CSS variables (`design.md` lists them). Components use the variables, never raw hex values.
- Each API client file in `src/api/` returns typed results. The types in `src/types/` mirror the backend `handler.py` schemas.
- Use real `<button>`, `<a href>` and `<label>` elements. Give icon-only buttons an `aria-label`. Touch targets must be at least 44 px.
- Icons are inline stroke SVG. The paths are in `design.md`. No emoji in the UI, and no icon font.
- Design for 375–430 px wide first. Larger screens center the app column at a max width of 480 px.

## Things to avoid

- Don't call Nominatim or Open-Meteo directly from the browser. Go through the backend (rate limits and caching).
- Don't store derived values such as distance, travel time or weather in the DB. Compute them, and cache weather.
- Don't add features outside the current milestone, even small ones. Put them under "Later" in `plan.md` instead.
