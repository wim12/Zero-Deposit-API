# Zero Deposit CRM API

A REST API for letting agents to manage property listings, built for the Zero Deposit technical task.

## Stack

- **FastAPI** — async-native, gives request/response validation and OpenAPI docs for free, minimal boilerplate for a service this size.
- **SQLAlchemy** — ORM, parameterised queries by default (protects against SQL injection).
- **Pydantic** — request/response schemas are kept separate, so internal fields (e.g. `hashed_password`) can never leak into a response.
- **PostgreSQL**, via Docker Compose, for local development, testing, and production alike — standardized on a single database per team guidance, rather than maintaining dual SQLite/Postgres config. I had used SQLite for initial testing, but switched based on David's advice.
- **JWT bearer auth** (python-jose + passlib/argon2) — stateless, standard for a CRM-style API.

## Setup

Requires Docker Desktop, runs and tested on python 3.14. Instructions are for Windows 11 Command Prompt

```bash
git clone https://github.com/wim12/Zero-Deposit-API.git
cd Zero-Deposit-API
copy zeroDeposit.env.example zeroDeposit.env
docker compose up --build
```

API available at `http://localhost:8000`, interactive docs via Swagger are available at `http://localhost:8000/docs`.

### Running tests

Postgres must be running first:

```bash
docker compose up -d db
pytest
```

Tests run against a dedicated `zero_deposit_test` database on the same Postgres instance, created automatically on first run and reset between test runs — kept separate from the `zero_deposit` dev database so tests never touch real data.

## API

| Method | Endpoint            | Auth | Description                        |
|--------|----------------------|------|-------------------------------------|
| POST   | `/auth/register`     | No   | Create a user (`role`: user/admin)  |
| POST   | `/auth/login`        | No   | Get a JWT bearer token              |
| GET    | `/properties`        | Yes  | List properties (`skip`, `limit` query params; `limit` capped server-side) |
| GET    | `/properties/search` | Yes  | Search properties by `address`, `postcode`, and/or `city` (AND logic; at least one required) |
| GET    | `/properties/{id}`   | Yes  | Get one property                    |
| POST   | `/properties`        | Yes  | Create a property (creator set from token, not request body) |
| DELETE | `/properties/{id}`   | Yes  | Delete a property (creator or admin only) |

## Optional items addressed

Comprehensive README, Expanded Test Suite, and Containerization — chosen since they most directly support "runs correctly out of the box" and demonstrate the security/architecture reasoning the brief asks for.

## Technical choices & design decisions

A few points where the brief was intentionally open-ended, and the reasoning behind the calls made:

**Design patterns used.** Dependency Injection throughout, via FastAPI's `Depends()` — routes declare what they need (a DB session, the current authenticated user) rather than constructing it themselves, which is what makes swapping the test DB in via `dependency_overrides` possible without touching route code. A DTO-style separation between input and output schemas (`UserCreate`/`UserOut`, `PropertyCreate`/`PropertyOut`) guarantees internal fields like `hashed_password` can never leak into a response, regardless of what gets added to the underlying model later.

**Argon2 over bcrypt for password hashing.** One of the dependencies used, `passlib`'s bcrypt backend has an incompatibility with `bcrypt >= 4.1` which is essentially a "password too long" error on its internal self-test, unrelated to the actual password being hashed. Instead of using an older library, the hashing scheme was switched to Argon2 entirely to avoid any errors. Claude recommended using either the older library, which could have lead to multiple security vulnerabilities, or Argon2, so I used the up-to date Argon2 library instead.

**Delete restricted to the property's creator, or an admin.** The brief doesn't explicitly state whether any authenticated user can delete any property, or only their own. Leaving delete open to all authenticated users is an unnecessary privilege risk for a production CRM, so delete was restricted simply to the creator of the property(or an admin, since that role already exists on the user model even though it doesn't gate anything else yet).

**Two-model schema split** (`UserCreate` / `UserOut`, never a single shared `User` schema) — guarantees a password hash can never accidentally be serialised into an API response, regardless of what future fields get added to the `User` model.

**No polymorphic `User`/`Admin` class hierarchy.** This was considered directly, since it's the pattern that would normally be reached for to extend admin-specific behaviour. It was deferred: the brief states admin has no distinct behaviour yet, so a class hierarchy would have empty override bodies with nothing to actually dispatch on. An `AdminCreate` Pydantic schema (`UserCreate` with `role` pinned to `admin`) was added at the schema layer, since that costs almost nothing — but it isn't wired to any endpoint (see below). I'd ultimately decided against adding this as it would add nothing except futureproofing at the moment, but would be  a code decision I'd look at adding for future production databases.

**No `register-admin` endpoint.** I was unsure based on the test brief on who would be allowed to create admins. Any user or just Admins themselves? Ultimately, as the admin's functionality in this case was the same as a users, I decided not to create a separate endpoint for this, which would require further authorization models and behaviour to justify it's inclusion.

**No logout endpoint.** JWTs are stateless — the server doesn't hold a session to invalidate, so there's nothing to "log out" server-side. Logout is a client-side concern (discard the token). A production system with real revocation requirements would need short-lived access tokens plus a refresh-token flow, or a server-side blocklist, but I would have seen that as outside the scope of this task. A simple JWT system of authorization is within the brief.

**Pagination on `GET /properties`, with a server-enforced cap.** `skip`/`limit` query params let callers page through results, but `limit` is capped server-side (`max_page_size` in `Settings`, currently 500) regardless of what a client requests — an unbounded "list everything" endpoint is a real risk once an agency has thousands of listings, so this seemed worth the small added cost even though it isn't explicitly asked for in the brief. Filtering (by city, postcode, etc.) was considered and left out, since the brief doesn't specify what should be filterable and guessing at that felt closer to unscoped feature-building than a clear improvement. I did add a search function, however, as this has been fairly invaluable to me in the past when dealing with CRM data.

**Creator is always derived from the authenticated user's token, never accepted as client input.** `PropertyCreate` intentionally has no `created_by_id` field — the value written to the database always comes from `current_user.id` on the server side. This closes off an obvious spoofing vector (a client claiming a property was created by someone else) without needing any extra validation logic.

**Two additional read endpoints beyond the brief's stated four** (`GET /properties/search`, and pagination on `GET /properties`) were added deliberately, on the reasoning that the brief specifies the fields a property should store (address, postcode, city) without saying they can only ever be looked up by ID — an "agent CRM" with no way to find a property except its numeric ID felt like an unrealistic gap. Search is a separate route rather than query params on the list endpoint because the two represent different caller intent (browsing the whole collection vs. locating a specific property), even though the underlying queries overlap.

**Sequential integer IDs, not UUIDs.** Considered switching primary keys to UUIDs to prevent ID enumeration, but the actual risk doesn't apply here: `GET /properties` already returns every property to any authenticated user, and there's no endpoint that restricts visibility to "your own" resources, so a sequential `id` doesn't expose anything an attacker couldn't already get by just listing properties. UUIDs would be the right call for further expansion of this project — but for the API as scoped, integer IDs are simpler, and provides an easier way to list through ID's than a full UUID system.

**No `GET /users/{id}` endpoint.** The brief's required capabilities are all property-related; there's no stated need to look up other users. Building one would also raise a privacy question the brief doesn't address. Should any authenticated user be able to see another user's email? I left this out for the same reason as `register-admin`, there was no real justification in the scope of this brief. 

**Postgres everywhere, not a SQLite/Postgres split.** Originally set up with SQLite for local dev/tests and Postgres via Docker for anything production-shaped. After a check-in with the team, standardized on Postgres for local development, testing, and production alike — one database to configure and reason about, rather than maintaining two, and no risk of subtle behavioural differences between them (e.g. `ilike` case-sensitivity, which is native in Postgres but only emulated by SQLAlchemy on SQLite).

**`.env` files are never committed.** `zeroDeposit.env` holds real secrets (`SECRET_KEY`, DB credentials) and is git-ignored; only `zeroDeposit.env.example`, with placeholder values, is tracked. Anyone cloning the repo copies the example and fills in their own values.

## AI Retrospective

This project was built with Claude assisting throughout. Where it helped:
- Fast, correct boilerplate for the FastAPI/SQLAlchemy/Pydantic wiring, auth dependency chain, and router structure.
- Assisting with the creation of some of the test suite, which is quite comprehensive and takes into account the security concerns mentioned in the brief
- Talking through architectural tradeoffs (polymorphism, admin bootstrapping, logout) before writing any code, which meant several features were deliberately *not* built rather than over-built.
- Assistance with structuring and wording the README

Where it needed correcting or gave advice worth pushing back on:
- Initially suggested `bcrypt` for password hashing; this surfaced a real `passlib`/`bcrypt` version incompatibility (`bcrypt >= 4.1` breaks passlib's internal backend self-test with a misleading "password too long" error). Resolved by switching to Argon2 rather than pinning an old, unmaintained bcrypt version.

- Left several settings-naming mismatches between `.env`, `config.py`, and the code referencing them (`SECRET_KEY` vs `secret_key`, `expire` vs `expiry` vs `expiring`) across a few iterations — caught immediately each time by `pydantic-settings`' strict validation rather than failing silently, but a reminder to name things consistently in one pass rather than iteratively. A good example of how the test suite helped in maintaining consistency across the codebase.

- When asked directly, Claude pushed back on adding class-based polymorphism for `User`/`Admin` and on building a `register-admin` endpoint, on the grounds that both would be premature abstraction / unresolved authorization surface area for what the brief actually requires. Agreed with that reasoning and left both out — a case of the AI arguing against extra scope rather than generating it, which is worth noting as the opposite of the usual complaint about AI-assisted code.

- Suggested `pandas` at one point for the properties list endpoint, but I decided to drop it as it would've added an unnecessary dependency for this project. I would use dataframes to manage the data coming from this API in an external script, 

- Route ordering: `/properties/search` was initially declared after `/properties/{property_id}` in the router file. Since FastAPI matches routes in declaration order and `{property_id}` is a wildcard path parameter, requests to `/properties/search` were being captured by the get-by-id route instead, with `"search"` failing to parse as an integer. Fixed by moving the static `/search` route above the wildcard route — general FastAPI lesson: specific paths must be declared before parameterized ones that could shadow them.
- A missing `Role` import in `app/routers/properties.py` wasn't caught by reading the code — it read as correct — only by actually running the permission-check test with two distinct users, which is a good demonstration of why the test suite (not just code review) matters.
- Two environment-specific dependency quirks surfaced only when actually running things, not from reading documentation: `python-multipart` isn't pulled in automatically by FastAPI despite being required for OAuth2 form-based login, and the local Starlette/FastAPI version installed expected `httpx2` rather than the commonly-documented `httpx` package for `TestClient`. Both were invisible until the code was actually executed.
- Manual testing through Swagger against the actual running app surfaced a real gap: app/main.py never called Base.metadata.create_all() on startup, so the database had no tables and every request failed with a 500. Both pytest and an earlier standalone DB script had masked this, since each independently created its own schema before running. Fixed by calling create_all at app startup. Good example of why running the actual app matters, not just running its automated tests.

## Other issues/Points

- I had some difficulty with installing Docker on my machine, as it wouldn't recognise my WSL installation. Some DISM powershell commands were used to reinstall this - Not a big problem but thought worth mentioning

- As you can see through my fairly comprehensive README, there were multiple times when I had to stop myself from adding additional features which would come under scope creep. I think I managed to recognise when various features wouldn't come under this brief and rethought things appropriately, but some additional features were added when I thought it would make sense to.

- Some minor issues with pip install and dependencies within my VENV. Fairly standard for python development

- I used Pycharm as my IDE for this, and ran on Python version 3.14
