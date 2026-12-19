# Architecture — and why it looks this way

This file explains the *reasoning* behind the project's structure and packages.
Update it whenever a significant decision is made.

## The big picture

```
Browser ──► React app (Vite, :5173) ──/api/*──► FastAPI (:8000) ──► PostgreSQL
                                                    │
                                                    ├──► RAWG API (game data)
                                                    └──► TMDB API (movie data)
```

- The **frontend** only draws the UI. It never talks to RAWG, TMDB or the database directly.
- The **backend** is the single gatekeeper: it checks who you are, talks to RAWG
  and TMDB (so their API keys never reach the browser), and reads/writes the database.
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
| **httpx** | HTTP client | Used to call RAWG and TMDB. Also powers FastAPI's test client. |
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

## How login works

HTTP has no memory: each request arrives with no link to the one before. Logging in
means giving the browser something it can show on every later request to prove who it is.

```
POST /login  (username + password)
   └─► check password ─► sign a token ─► Set-Cookie: session=<token>
GET /me      (browser attaches the cookie by itself)
   └─► check signature + expiry ─► load user from database ─► 200, or 401
```

| Endpoint (under `/api/v1/auth`) | Job |
|---|---|
| `POST /login` | Checks the password and sets the session cookie. |
| `POST /logout` | Deletes the cookie. |
| `GET /me` | Returns the logged-in user. The frontend calls this on page load, because JavaScript can't read the cookie. |
| `POST /change-password` | Replaces the password (at least 12 characters) and lifts the temporary-password block. |

| File | Job |
|---|---|
| `app/security.py` | Password hashing and token signing. Knows nothing about HTTP or the database. |
| `app/api/deps.py` | Works out who is making a request, and whether they're allowed to. |
| `app/api/auth.py` | The endpoints above. |
| `app/login_limit.py` | Counts failed logins and decides when to refuse more. |
| `app/api/errors.py` | Gives every error we raise the same shape. |
| `app/schemas/auth.py` | Request and response shapes. `UserResponse` lists what may leave the server, so the password hash can't slip out. |

### What is in the token?

It's a **JWT**: a small piece of JSON plus a signature made with `JWT_SECRET`. It holds the
user's ID, an expiry date (7 days) and a password fingerprint (explained below). It is
*signed, not encrypted*: its owner could read it, but changing it breaks the signature.
Anyone who knows `JWT_SECRET` can log in as anybody, so the app refuses to start with a
short or placeholder secret.

### Why a cookie and not `localStorage`?

The common alternative is to keep the token in `localStorage` and attach it with
JavaScript. But then *any* script on the page can read it, so a single cross-site scripting
(XSS) bug or bad npm package could copy it and use it elsewhere for days. Each cookie
setting closes off something specific:

| Setting | Effect |
|---|---|
| `HttpOnly` | JavaScript can't read the cookie, so a malicious script can't steal it. It could still make requests while the page is open, so XSS still matters. |
| `Secure` | Only sent over HTTPS. Chrome and Firefox make an exception for `http://localhost`. In Safari, set `COOKIE_SECURE=false` in `.env` for local development. |
| `SameSite=Strict` | Not sent on requests started by other websites. |
| `Path=/api` | Only sent to the API, not with every image and script. |

**The trade-off is CSRF** (cross-site request forgery). Browsers attach cookies
automatically, so another site could try to submit a form to our API while you're logged
in. `SameSite=Strict` stops the cookie going along with it. `Strict` sometimes annoys
people, because following a link from another site looks logged out. That doesn't
affect us: our page itself needs no cookie, and the API calls it then makes are same-site.
Two rules keep this safe: `GET` endpoints must never change data, and untrusted content
shouldn't be hosted on a sibling subdomain, which browsers count as the same site.

### Why look up the user on every request?

A JWT can be checked without the database, but then it would stay valid until it expires,
even if you deactivate the account. One primary-key lookup is cheap, and it means:

- `deactivate-user` takes effect on the next request.
- Changing or resetting a password ends all of that user's existing sessions. The token
  carries a fingerprint of the stored password hash; a new password means a new hash, so
  old tokens stop matching. This needs no extra column or sessions table.

**Known limit:** logging out deletes the cookie from that browser, but the server keeps no
list of tokens, so a copy made earlier would work until it expires or the password
changes. If we ever want a "log out this device" list, we'd add a sessions table.

### Forcing a new password

Endpoints say who may call them through the type of their `user` parameter:

- `ReadyUser`: logged in *and* has chosen their own password. **Use this by default.**
- `CurrentUser`: also accepts temporary passwords. Only for `/me` and `/change-password`;
  without it, a new user could never reach the page that lets them continue.

```python
@router.put("/review")
def save_my_review(user: ReadyUser, ...) -> ...:
```

If a whole group of endpoints needs a login but not the user's details, put the check on the
router instead, as `app/api/games.py` does. Then it can't be forgotten on a new endpoint.

The check lives on the server because a frontend redirect is only a convenience: anyone can
call the API directly.

### Smaller decisions

- **One message for every failed login.** Wrong password, unknown user and deactivated
  account look identical, so the form can't be used to find out who has an account. We even
  check a dummy hash for unknown usernames, since a faster reply would give it away.
- **Errors have a code and a message**, like
  `{"detail": {"code": "password_change_required", "message": "..."}}`. The frontend acts on
  the code, so the wording can change freely. (FastAPI's own 422 validation errors keep
  their built-in format, where `detail` is a list.)
- **A wrong current password gives 400, not 401.** The frontend can then treat 401 as
  "your session has ended" every time.

### Limiting failed logins

Argon2 makes each guess slow, but a patient attacker could still leave a script running. So
failures are counted over the last 15 minutes, and there are two limits:

| Limit | Stops |
|---|---|
| 5 failures for one username from one address | Guessing one person's password. |
| 20 failures from one address, across all usernames | Trying a few common passwords on lots of usernames. |

Past a limit, the server answers `429 Too Many Requests` without checking the password, and
says how long to wait. People who are already logged in aren't affected.

**Why not simply lock the account?** Then anyone who knows your username could keep you
locked out by typing wrong passwords on purpose. Counting per address means they only block
themselves. The trade-off is that someone with many addresses gets five guesses from each.
That's acceptable here because passwords are at least 12 characters.

**Why a database table?** A counter in memory would be simpler, but it would reset whenever
the server restarts, and each copy of the server would keep its own count. In
`login_attempts`, one row is one failure. Rows are deleted after a successful login, which
also clears out everybody's expired ones.

**Why count the attempt *before* checking the password?** Imagine 100 guesses arriving at
once. If each were counted afterwards, all 100 would see "no failures yet" and get in. So
`start_attempt` records a failure first, and a correct password removes it. Attempts from
one address also take turns to be counted, using a PostgreSQL *advisory lock* (a lock on a
number we choose, rather than on a row).

**Smaller details**

- Unknown usernames are counted too, so being blocked doesn't reveal who has an account.
- Retrying while blocked doesn't make the wait longer.
- An IPv6 connection usually comes with a huge block of addresses, so we count the whole
  block (a "/64") as one.
- `reset-password` lifts the username limit for that person.

**When deploying:** behind a reverse proxy, every request seems to come from the proxy, so
everyone would share one limit. The proxy must put the visitor's real address in the
`X-Forwarded-For` header, replacing anything the visitor sent. Uvicorn must also be told to
trust that proxy, and only that proxy, with `--forwarded-allow-ips`. If it trusted everyone,
attackers could invent a new address for every guess.

## How the frontend fits together

| Folder (in `frontend/src`) | Job |
|---|---|
| `api/` | The only code that calls the backend. `client.ts` wraps `fetch`; `auth.ts` has one function per endpoint, with types mirroring the Pydantic schemas. |
| `auth/` | Who is logged in: the shared query, login/logout hooks and route guards. |
| `media/` | What every media type shares: the search form, result cards and details page layout. |
| `games/`, `movies/` | What's particular to one type: its data hooks, card and search parameters. |
| `reviews/` | The review list, cards and form. |
| `pages/` | One component per URL. |
| `components/` | Reusable pieces with no knowledge of a particular page. |
| `App.tsx` | The map from URLs to pages. |
| `test/` | Test setup, and a fake backend that stands in for the real one. |

Each layer only uses the ones below it: **page → hook → API function → `request()`**. When
an endpoint changes, the fix starts in one file in `api/`, and TypeScript points out
everything else affected.

### Why wrap `fetch`?

`fetch` only throws if no response arrives. A 401 or 500 counts as "success", which is easy
to forget. `request()` turns every kind of failure into an `ApiError` with a `status`, a
`code` to act on and a `message` that is safe to show. Pages never deal with raw responses.

### Where is "logged in" stored?

Only the server really knows, since JavaScript can't read the cookie. So we treat it like
any other server data: a TanStack Query called `current-user`, which asks `GET /me`. Every
component that needs the user reads the same cached answer, so there's no separate copy to
get out of step. It has four states:

| State | Meaning | What you see |
|---|---|---|
| pending | Haven't heard back yet | "Loading…", so the login page doesn't flash up on refresh |
| error | Couldn't find out (server down) | An error with a "Try again" button |
| `null` | Nobody is logged in | The login page |
| a `User` | Logged in | The site |

`null` and "error" are kept apart on purpose: if the server is down, telling people to log
in again would be misleading.

Logging in, logging out and changing password update that cached answer directly. They also
clear all other cached data, so the next person on a shared computer can't see the last
person's.

### Route guards

In `App.tsx`, pages are nested inside guards that mirror the backend:

| Guard | Backend equivalent | Otherwise goes to |
|---|---|---|
| `RequireLogin` | `CurrentUser` | `/login`, then back to the page you wanted |
| `RequireOwnPassword` | `ReadyUser` | `/change-password` |

New pages belong inside both, next to `GameSearchPage`. Guards only decide *what to show*. Anyone
can edit JavaScript in their own browser, so the backend's checks are the real protection.

A session can also end while you're using the site. Any request may be the one to discover
it, so `auth/session.ts` watches for the `not_authenticated` code in one place. It sets the
current user to `null`, and the guards do the rest.

### How it's tested

Tests render the whole app and use it like a person would: type in a labelled field, click a
button, look for text. Only `fetch` is faked, so the pages, hooks, guards and API client are
all exercised together, and tests survive internal refactoring.

## How game search works

```
GameSearchPage ─► useGameSearch ─► GET /api/v1/games ─► RawgClient ─► RAWG
   (URL holds       (remembers       (checks login       (translates
    the search)      answers)         and input)          both ways)
```

| Endpoint (under `/api/v1/games`) | Job |
|---|---|
| `GET /` | Search and filter, 20 games per page. With no filters, it browses everything. |
| `GET /filters` | The platforms and genres to offer in the dropdowns. |
| `GET /{id}` | Full details for one game. |

| File | Job |
|---|---|
| `backend/app/providers/rawg.py` | The only file that knows how RAWG names things. |
| `backend/app/schemas/games.py` | *Our* description of a game. |
| `backend/app/api/games.py` | The endpoints: checks input and turns failures into tidy errors. |
| `frontend/src/games/` | The data hooks and result card. The search form is shared, in `media/`. |

### Why translate RAWG's data?

We could pass RAWG's replies straight to the browser, but then its quirks would spread
everywhere: nested platform objects, fields that are sometimes missing, sometimes null.
Translating in one place means the rest of the app sees a small, predictable shape. If RAWG
changes or we switch to another service, one file changes.

RAWG is also **edited by the public**, so we treat its data as untrusted. For example, a
"website" that isn't an `http(s)` link is dropped, since a `javascript:` link could run code.

### Why does the search live in the URL?

Searching changes the address to something like `/?query=zelda&sort=metacritic`. The page
reads its state *from* the address rather than keeping its own copy. Refreshing, bookmarks,
sharing a link and the back button then all work without extra code.

### Looking after the RAWG quota

RAWG's free plan limits requests per month, so we avoid asking twice:

- Typing doesn't search until you press Enter. Choosing a filter does, as that's one request.
- TanStack Query remembers searches for 10 minutes and games for an hour.
- Platforms and genres are a fixed list in our code, because they almost never change.

Each browser has its own memory, so two people opening the same game costs two requests.
If that becomes a problem, the next step is a cache on the backend.

### Things we learned about RAWG

- **Sorting needs "exact" mode.** RAWG normally matches games containing *any* of your
  words. Sorting "the witcher 3" by score then puts Zelda first. So every order except "Best
  match" sends `search_exact`.
- **"Newest" stops at today**, because RAWG lists placeholder dates as far off as 2033. Pick
  a "To year" to see upcoming games.
- **Images are resized.** Originals can be over 300 KB each, and a page shows 20. Asking
  RAWG's image server for a smaller copy cut a typical cover to about 50 KB. This is an
  undocumented feature, so if covers ever break, look at `_resized` first.
- **The API key is part of the request URL**, so we never log URLs or raw network errors.
- **RAWG asks for credit** wherever its data is used, hence the link in the footer.

### Two kinds of user score

The game page shows the average from *this* site's users, out of 10, and RAWG users'
average, out of 5. They're labelled separately because they come
from different people on different scales.

## How movie search works

The path is the same as for games, with TMDB at the end: `MovieSearchPage` → `useMovieSearch` →
`GET /api/v1/movies` → `TmdbClient` → TMDB. These are the differences:

- **Text or filters, not both.** TMDB has two separate endpoints. `/search/movie` takes text but
  no genre, score or sort order. `/discover/movie` takes those but no text. We could fetch many
  text results and filter them ourselves, but page counts and totals would then be wrong. So the
  form hides the filters during a text search, and the API answers `400 filters_with_query`
  instead of quietly ignoring half of what was asked.
- **TMDB stops at page 500**, so we never link further. It also stops counting at about 20,000
  results, which is why browsing everything says "20,001 movies".
- **Some lists need a minimum number of votes.** Otherwise "TMDB score" would start with films
  rated 10 by one person. Sorting or filtering by score needs 300 votes; "Newest" and "Title"
  need 10. A text search still finds everything.
- **We show the wide "backdrop" picture**, falling back to the tall poster, so movies fit the
  same cards as games.
- **TMDB requires credit:** its name and a set sentence, which are in the footer.

## How reviews work

Each person can write **one review per game or movie** and edit it whenever they like. That keeps the
average fair: nobody counts twice.

### The tables

```
users ──┐
        ├──< reviews ──< review_scores
media_items ──┘
("──<" means "has many")
```

| Table | One row is... | Main columns |
|---|---|---|
| `media_items` | something that has been reviewed | `media_type`, `external_id` (RAWG's or TMDB's ID), `title`, `image_url` |
| `reviews` | one person's review of one item | `user_id`, `media_item_id`, `would_recommend`, plus `hours_played` (games) or `first_watch` and `watch_reason` (movies) |
| `review_scores` | one category of one review | `review_id`, `category`, `score`, `text` |

**Why give scores their own table?** The obvious design is a column per rating:
`gameplay_score`, `gameplay_text`, `audio_score`... But a book has no gameplay, so every new
media type would add columns that are empty for everything else. With one *row* per category,
new categories need no change to the tables. The categories for each media type are listed in
`app/media.py`, and the API sends that list to the frontend, which builds its form from it.

**What about fields that only one type has?** `hours_played`, `first_watch` and `watch_reason`
are ordinary columns that stay empty (null) for other types. That's the very thing we avoided for
scores, so why accept it here? There are only a few of them, and a real column has a real type
that the database checks. If a type ever needs many, its own table would be the better choice.

Each type's request schema adds its own fields to a shared one: `GameReviewRequest` and
`MovieReviewRequest` both extend `ReviewRequest`. `save_review` copies whatever was added, so it
doesn't need to know which type it's saving. On the frontend, `reviews/extraFields.ts` does the
same job for the form.

**Why a `media_items` table, when RAWG and TMDB have the details?** Reviews point at "a media item", not
"a game", which is what let movies join without changing this table. We only store items that have been
reviewed, plus their title and cover, so the "My reviews" page doesn't need to call anyone.

### Let the database enforce the rules

The code checks its input, but the database has the final say:

- A **unique constraint** on (`user_id`, `media_item_id`) makes a second review impossible.
- **Check constraints** only allow scores from 0 to 10 in steps of 0.5.
- **Foreign keys** mean a review can't belong to a missing user or game.

Code can have bugs and gets rewritten. Constraints protect the data regardless.

### The endpoints

| Endpoint (under `/api/v1/games/{id}` or `/api/v1/movies/{id}`) | Job |
|---|---|
| `GET /reviews` | Everyone's reviews, the average and the list of categories. |
| `PUT /review` | Write *or* edit your own review. |
| `DELETE /review` | Delete your own review. |

`GET /api/v1/my-reviews` lists everything *you* have reviewed. It sits outside `/games`
and `/movies` because it covers both. It needs only our own database, thanks to the
title and cover kept in `media_items`, so it works even when RAWG or TMDB is down.

**Why `PUT` for both?** `PUT` means "make it look like this". Sending it twice has the same
result as sending it once, so a double-click or a retry is harmless. It also means the
frontend needs only one save function.

**Nobody can edit someone else's review**, because there's no way to ask for it. The
address doesn't include a review ID or user ID; the server takes "whose" from the session.

**What if two saves arrive together?** Both might see "no review yet" and both try to create
one. `save_review` locks the item's row in `media_items` first, so they take turns: the
first creates the review and the second edits it.

### Keeping lists up to date after a change

The same review appears on the game or movie page and on "My reviews", and each has its own cached
request. Every review request's cache key starts with `reviews`, so saving or deleting marks
them all as out of date in one go, rather than having to remember which pages are affected.

### Average user score

It's the average of everyone's **Overall** rating, rather than of every category,
because Overall is the reviewer's own verdict. It's worked out from the reviews each time
instead of being stored, so it can never be out of date.

| File | Job |
|---|---|
| `backend/app/media.py` | Media types and their rating categories. |
| `backend/app/reviews.py` | Finding, saving and deleting reviews of any media type. |
| `backend/app/api/reviews.py` | The endpoints, for games and movies. |
| `frontend/src/reviews/` | The review list, cards and form. |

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

## Designed for more than one media type

Games came first, and movies were the test of whether the design really was modular.

**What needed no change:** the tables for media items and scores, finding and deleting reviews,
averages, and the rule of one review each. **What had to be pulled apart first:** talking to an
outside service, turning its failures into errors, and most of the frontend's search and details
pages. These had been written for games, and are now shared:

| Shared piece | Job |
|---|---|
| `backend/app/providers/json_api.py` | Calls an outside service, checks the reply and keeps the API key out of the logs. |
| `provider_errors` in `backend/app/api/errors.py` | Turns a provider's failures into 404 or 502 errors. |
| `backend/app/schemas/search.py` | The shape of a page of results, whatever they are. |
| `frontend/src/media/` | Search form, results, cards and details page. |

**Why wait until now to share them?** With only games, we'd have been guessing which parts other
types have in common. With two real examples we can see it.

**Why isn't there a common `Provider` class?** RAWG and TMDB turned out to share *how* they're
called, but not *what* you can ask: the filters differ, and TMDB splits text search from
browsing. Nothing in our code needs to treat them as interchangeable, so a shared interface would
only hide those differences.

**Why separate endpoints for `/games` and `/movies`**, rather than one `/media/{type}`? Each has
its own filters, details and review fields. Separate endpoints let FastAPI check and document
each one exactly. They're short, because the work happens in shared functions.

### Adding another media type

Say, books:

1. **`backend/app/media.py`:** add the `MediaType` and its rating categories.
2. **`backend/app/schemas/`:** describe a book and its search. If its reviews have extra fields,
   add a `BookReviewRequest`, columns of the same names in `models/review.py`, and a migration.
3. **`backend/app/providers/`:** write a client that uses `JsonApi`. Add its key to `config.py`,
   `.env.example` and `tests/conftest.py`.
4. **`backend/app/api/`:** add `books.py`, and the three review endpoints in `reviews.py`.
   Include both routers in `main.py`.
5. **Frontend:** add `'book'` to `MediaType` in `api/reviews.ts`. TypeScript then points out
   everywhere that needs a decision, such as the review form's extra fields.
6. **Frontend pages:** add `api/books.ts`, a `books/` folder and two pages, using `movies/` as
   the pattern. Add the routes to `App.tsx` and a link to `AppLayout`.
