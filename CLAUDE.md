# Game/Media Review Website
Implement a game review website (private, invite only) that enables users to search for video games using relevant search filters. 
When selected, information about the game should display (name, title, platform(s), developer(s), publisher(s), metacritic average review score, average user score).

## Implementation Details
Users will be provided with accounts they can use to log in. Accounts will be linked to saved review data in a relational database, enabling persistent storage.

A modular design that enables expansion to further media categories would be beneficial. I will expand the scope to include TV shows, movies and books at a later date.
### Video Game Reviews
Users can leave their own review for a game, giving it a rating from 0-10 in increments of 0.5 for the following categories: 
1. Gameplay
2. Systems Design
3. Audio/Sound Design
4. Graphics/Art Direction
5. Overall

- Text fields for users to add text for each of these categories
- Check box for if user would recommend
- Hours played

RAWG is the game database of choice for all video game-related API queries.

### Movie Reviews
As with games, users can leave their own reviews (1 editable review per user per movie). Ratings range from 0-10 in increments of 0.5 for the following categories:
1. Cinematography
2. Plot/Narrative
3. Character Dialogue/Writing
4. Enjoyability/Fun Factor
5. Overall

- Text fields to add text for each category.
- check box for if user would recommend.
- check box for first time watching.
- Text field for 'what drew you to this film/made you want to watch it?'

TMDB is the movie database of choice for all movie-related API queries. 

### Accounts & Invite-Only Access
There is **no public sign-up endpoint or page**. Accounts are created by an admin:

1. **Admin CLI (primary method):** `python -m app.cli create-user --username <name> --email <email> [--admin]`
   - Generates a random one-time temporary password, prints it once, and stores only its Argon2 hash.
   - Sets `must_change_password = true`; on first login the user is forced to choose a new password before any other endpoint is usable.
   - Companion commands: `list-users`, `reset-password <username>` (new temp password + `must_change_password`), `deactivate-user <username>` (sets `is_active = false`; reviews are kept).
   - The first admin is bootstrapped with this CLI; it needs only shell + database access, never an HTTP endpoint.
2. **Invite codes (later, optional):** admins generate single-use, expiring invite codes from an admin page; registration requires a valid unused code. Stored as hashes in an `invites` table.

`users` table columns: `id`, `username` (unique), `email` (unique), `password_hash`, `is_admin`, `is_active`, `must_change_password`, `created_at`.

## Tech Stack
- **Frontend** (`/frontend`): React 19 + **TypeScript**, built with **Vite**
  - Styling: Tailwind CSS v4 (`@tailwindcss/vite` plugin)
  - Routing: `react-router`
  - Server state / fetching: `@tanstack/react-query`
  - Testing: Vitest + React Testing Library (`@testing-library/react`, `jest-dom`, `user-event`), jsdom
  - Linting: oxlint (`typescript/no-explicit-any` is an error); type-checking: `tsc`
  - Dev server proxies `/api` → `http://localhost:8000`
- **Backend** (`/backend`): Python 3, dependencies in `requirements.txt` / `requirements-dev.txt`, virtualenv at `backend/.venv`
  - Web framework: FastAPI, served by uvicorn
  - ORM: SQLAlchemy 2.x; migrations: Alembic
  - DB driver: psycopg 3
  - Config: pydantic-settings (reads `backend/.env`; see `backend/.env.example`)
  - Auth: argon2-cffi (password hashing), PyJWT (login tokens)
  - RAWG client: httpx
  - Testing: pytest; linting/formatting: ruff; type-checking: mypy (strict)
- **Database:** PostgreSQL

## Common Commands
All backend commands run from `/backend` with the virtualenv active (`.venv\Scripts\activate` on Windows, `source .venv/bin/activate` on macOS/Linux). All frontend commands run from `/frontend`.

**Setup**
- Backend: `python -m venv .venv` then `pip install -r requirements-dev.txt`
- Frontend: `npm install`

**Run**
- API server: `uvicorn app.main:app --reload` (http://localhost:8000, docs at `/docs`)
- Frontend dev server: `npm run dev` (http://localhost:5173)

**Database**
- Create migration after changing models: `alembic revision --autogenerate -m "describe change"`
- Apply migrations: `alembic upgrade head`
- Roll back one migration: `alembic downgrade -1`

**Accounts**
- Create user: `python -m app.cli create-user --username <name> --email <email> [--admin]`
- Reset password: `python -m app.cli reset-password <username>`
- List users: `python -m app.cli list-users`
- Deactivate user: `python -m app.cli deactivate-user <username>`

**Tests & the database:** `pytest` uses a separate `<db name>_test` database (auto-created on first run); each test is rolled back, so real data is never touched.

**Test / lint / type-check (Definition of Done)**
- Backend: `pytest`, `ruff check .`, `ruff format --check .`, `mypy app tests`
- Frontend: `npm run test`, `npm run lint`, `npm run typecheck`, `npm run build`

## Code Conventions & Rules
- **Type Safety:** Never use `any` in TypeScript. Always use Python type hints on function signatures.
- **Error Handling:** Backend endpoints must raise structured HTTP exceptions; frontend API clients must handle non-2xx responses gracefully.
- **Scope:** Do not install new third-party packages without asking first.
- **Definition of Done:** Before finishing a task, run the relevant test suite (`pytest` or `npm run test`) and type-checker/linter to verify zero regressions.

## Architecture & Data Flow
- **API Contract:** Backend exposes REST endpoints under `/api/v1/...` with Pydantic schemas.
- **Frontend Fetching:** All API calls live in `/frontend/src/api/` and map strictly to backend response shapes.
- **Database:** Relational models live in `/backend/app/models/`. Always create a migration file when altering schemas.

## Learning Experience
I want this to be a learning experience for me. I want easy to follow documentation on the reasoning behind the architecture for this site
