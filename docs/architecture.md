# Architecture — and why it looks this way

This file explains the *reasoning* behind the project's structure and packages.
Update it whenever a significant decision is made.

## The big picture

```
Browser ──► React app (Vite, :5173) ──/api/*──► FastAPI (:8000) ──► PostgreSQL
                                                    │
                                                    └──► RAWG API (game data)
```

- The **frontend** only draws the UI. It never talks to RAWG or the database directly.
- The **backend** is the single gatekeeper: it checks who you are, talks to RAWG
  (so the RAWG API key never reaches the browser), and reads/writes the database.
- In development, Vite *proxies* `/api` requests to the backend, so the frontend can
  use relative URLs and you avoid CORS headaches.

## Backend choices

| Package | Role | Why this one |
|---|---|---|
| **FastAPI** | Web framework | Built on Pydantic, so request/response schemas are just typed Python classes. Generates interactive API docs at `/docs` for free. |
| **uvicorn** | Server | FastAPI is an "ASGI app"; uvicorn is the program that actually listens on a port and runs it. |
| **SQLAlchemy** | ORM | Lets you describe tables as Python classes and query with Python instead of raw SQL strings. The most widely used Python ORM. |
| **Alembic** | Migrations | Databases don't change shape on their own. A migration is a versioned script ("add column X") so every copy of the database can be upgraded the same way. Made by the SQLAlchemy authors. |
| **psycopg** | Postgres driver | The low-level library SQLAlchemy uses to actually speak to PostgreSQL. |
| **pydantic-settings** | Config | Reads `.env` into a typed settings object; the app fails fast at startup if a required value is missing. |
| **argon2-cffi** | Password hashing | Passwords are never stored — only a slow, salted hash. Argon2 is the current recommended algorithm. |
| **PyJWT** | Login tokens | After login, the server issues a signed token; later requests present it to prove identity without re-sending the password. |
| **httpx** | HTTP client | Used to call RAWG. Also powers FastAPI's test client. |
| **pytest / ruff / mypy** | Quality | Tests, lint + formatting, and static type checking (enforces the "type hints everywhere" rule). |

## Frontend choices

| Package | Role | Why this one |
|---|---|---|
| **Vite** | Build tool / dev server | Fast, the current standard for new React apps (Create React App is deprecated). |
| **TypeScript** | Language | Catches mistakes before running the code, and lets the API client types mirror the backend's Pydantic schemas exactly. |
| **Tailwind CSS** | Styling | Utility classes in the markup instead of separate CSS files; consistent spacing/colour scales. |
| **react-router** | Pages | Maps URLs (`/login`, `/games/:id`) to components. |
| **TanStack Query** | Server data | Handles loading/error states, caching and refetching of API data so components don't each reimplement it. |
| **Vitest + Testing Library** | Tests | Vitest reuses Vite's config; Testing Library tests components the way a user sees them (by text and role). |
| **oxlint** | Linting | Ships with the Vite template; very fast. Configured to forbid `any`. |

## Invite-only accounts

There is deliberately no public "sign up" endpoint — the safest endpoint is one that
doesn't exist. Accounts are created from the command line (`python -m app.cli create-user`),
which requires shell and database access. The CLI issues a one-time temporary password and
flags the account `must_change_password`, so the admin never knows the user's real password.

## How the database code fits together

| File | Job |
|---|---|
| `app/config.py` | Reads `backend/.env` into a typed `Settings` object. Also rewrites `postgresql://` to `postgresql+psycopg://` so SQLAlchemy uses psycopg 3, not the old psycopg2 driver. |
| `app/db.py` | Creates the **engine** (the connection pool) and **sessions** (one unit of work, such as one request). Defines `Base`, which every model inherits from. |
| `app/models/` | One file per table. Each model is imported in `models/__init__.py` so Alembic can see it. |
| `migrations/` | Alembic. `env.py` takes the URL from `config.py`, so credentials live only in `.env`. |

**The migration workflow:** edit a model, run `alembic revision --autogenerate -m "..."`,
**read the generated file** (autogenerate is a helpful first draft, not always right),
then run `alembic upgrade head`. Migration files are committed to git. That's how every
copy of the database (yours, a server's) ends up with the same structure.

**Why a separate test database?** Tests create and delete data freely. Running them against
`media-review-app_test` means a test run can never damage your real reviews. Each test runs
inside a transaction that's rolled back at the end, so every test starts from an empty,
predictable state.

## Designed for more media types later

Games come from RAWG today; TV, movies and books will come from other APIs later. The plan:

- A generic **media item** concept (`media_type` = game / movie / tv / book, plus the
  external provider's ID), so reviews point at "a media item", not specifically "a game".
- One **provider module per external API** (`rawg` now, others later) behind a shared
  interface (`search`, `get_details`), so adding a media type means adding a provider,
  not rewriting the review system.
- Review categories are currently game-specific (Gameplay, Systems Design, …); they'll be
  defined per media type so a book can have different categories.
