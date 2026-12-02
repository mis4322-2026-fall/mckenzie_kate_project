# Build Log

## INC-01: Django/SQLite authentication foundation

### Requirements

FR-01, FR-17 and foundation FR-09; AC-02, AC-04, AC-42 and foundation portions of AC-01/AC-03. Scope follows the design's first increment only.

### Changes

Created `config` project, `movies` app, SQLite authentication/session tables, public welcome, built-in login, server-protected dashboard, and CSRF-protected POST logout. Added responsive shared templates/CSS, interactive ordinary demo-user creation, dependency pins, ignored local data/secrets, setup guide and authentication tests. No credentials are stored in source.

### How to run and demonstrate

Follow [README](../README.md) to install, migrate, create a fictional account and run the server. Open welcome, log in, view the dashboard, log out and request `/dashboard/` directly. Use an incorrect password to show rejection. Capture the three screenshots described in [bootstrap report](03-bootstrap.md).

### Checks and actual results

November 16, 2026: migrations succeeded; Django check found no issues; migration consistency check reported no changes; 8 tests passed. Local HTTP returned 200 for welcome and 302 to login for anonymous dashboard. [Detailed evidence](03-bootstrap.md#3-verification-results).

| Criterion | Current evidence / status |
|---|---|
| AC-02 | Passed: invalid-login error, no session and no dashboard access |
| AC-04 | Passed: CSRF-protected POST logout ends session; dashboard requires login again |
| AC-42 | Partial: public welcome passes automated/HTTP checks; required registration link deferred to INC-02 |
| AC-01 (foundation) | Passed: valid login redirects to protected dashboard; popular movies/navigation pending INC-03 and later |
| AC-03 (foundation) | Passed for the only implemented application route, dashboard; other protected routes pending later increments |

Browser checks/screenshots remain unverified. All other Must requirements remain pending their designed increments; no whole-project completion is claimed.

### Student explanation

Pending: Please explain the virtual environment, project versus app, SQLite storage, and the request/session flow that protects the dashboard. Explain the purpose of POST and CSRF on logout. The student has not yet supplied a response.

### Open issues

Required screenshots and manual review remain pending; Deliverable 3 evidence is incomplete. FR-17's create-account link waits for INC-02 registration. Full FR-09/AC-01 and all-route AC-03 remain partial by design. Next increment: INC-02 registration and automatic login. No design scope or stable IDs were changed.

## INC-03: TMDb connectivity checkpoint

### Requirements

Verify server-side TMDb access as a prerequisite for Browse by Genre (FR-16 / INC-04) and Surprise Me (FR-11 / INC-05). This checkpoint covers integration evidence for AC-40 and part of AC-43. Feature acceptance remains pending.

### Changes

Added a shared Python service for TMDb movie genres and one page of popular movie candidates. The service sends the environment token in an HTTPS Authorization header, uses a 10-second socket timeout, validates record IDs and names or titles, and reports configuration, network, HTTP and malformed-response errors. The Django command checks both endpoints and treats empty results as a failed connectivity checkpoint. The website still uses its existing templates, sign-in and sign-out flow, and SQLite schema.

### How to run and demonstrate

Follow the [README credential setup](../README.md#tmdb-connectivity-checkpoint), then run `.venv/bin/python manage.py check_tmdb` from the project root with the token available to that process. A pass prints HTTP 200, a positive count and a sample record for each endpoint.

### Checks and actual results

December 2, 2026.

| Endpoint | Authenticated status | Count | Sample |
|---|---|---:|---|
| `/3/genre/movie/list` | HTTP 200 | 19 | Action (ID 28) |
| `/3/movie/popular` | HTTP 200 | 20 | The Hunger Games: Sunrise on the Reaping (ID 1300968) |

- The authenticated `manage.py check_tmdb` run with network access passed and verified IDs and names or titles for every returned record.
- A local check using fictional HTTPS responses exercised both success paths, the bearer header, the 10-second timeout setting, connection cleanup, HTTP 401/429/503, invalid JSON, missing or malformed records, a timeout, and an empty list.
- Django system check found no issues, the migration consistency check found no changes, and all eight existing authentication tests passed. `pip check` found no broken requirements. No browser check was run.
- Git ignore checks confirmed that `.env` and `db.sqlite3` are ignored. `.env` is untracked, and the tracked `.env.example` contains only placeholders.

### Student explanation

Pending. Explain how the management command and later Django views can share the service, where the token comes from, and why an unauthenticated HTTP 401 confirms reachability while HTTP 200 with valid records confirms usable access.

### Open issues

Full AC-43 and the planned TMDb terms/attribution review remain open.

## INC-04: Genre validation and caching checkpoint

### Requirements

Implement the backend portion of FR-16 and FR-04. Cover AC-35 validation, the ALL matching rule from AC-34, and the genre catalog and discovery failure paths from AC-40. The Browse by Genre interface and Surprise Me remain pending.

### Changes

The genre workflow uses the existing TMDb service to retrieve official IDs and names. Django's local-memory cache stores a catalog per language for 24 hours. The first access after expiry refreshes it. An unavailable or empty catalog produces a retry message when a refresh is needed, and the next access retries TMDb.

Django validates all submitted IDs against the catalog, requires a selection, and removes duplicate IDs. Discovery sends a comma-separated `with_genres` parameter and checks each result for every selected genre. Discovery errors and successful empty results are handled separately. The existing website routes, templates, authentication and database schema are preserved. The design now documents the validation and cache lifecycle and shows the genre path in the architecture and user-flow diagrams.

### How to run and demonstrate

Run `.venv/bin/python manage.py test movies.test_genres --verbosity 2` from the project root. The tests simulate repeated genre parameters, advance the cache clock by 24 hours without waiting, and simulate API outages without credentials. With local credentials configured, `.venv/bin/python manage.py check_tmdb` checks the existing live genre and popular endpoints.

### Checks and actual results

December 2, 2026.

| Check | Actual result |
|---|---|
| `.venv/bin/python manage.py test --verbosity 2` | 17 passed. Eight existing authentication tests and nine new genre tests. |
| Genre validation and matching | Single and repeated selections passed. Missing, malformed and unknown IDs stopped discovery. Only the movie with both selected genres was returned in the controlled multi-genre scenario. |
| Cache and API failure behavior | Cached records were reused through second 86,399 and refreshed on access at second 86,400. Tests covered language separation, failed refresh and retry, HTTP 503, timeout, malformed JSON or records, empty catalog, discovery failure and empty results. |
| Django check and migration consistency | No system-check issues and no migration changes. All existing migrations were already applied. |
| Live `check_tmdb` with network access | Both endpoints returned HTTP 200. TMDb returned 19 genre records and 20 popular movie records. Discovery was verified with controlled responses. |

### Student explanation

Pending. Explain where the official genre IDs come from, why Django validates each submitted ID even when the future interface lists valid choices, what happens on the first access after expiry, and how the discovery query and result check enforce ALL matching.

### Open issues

Browse by Genre UI, recommendations, Surprise Me, and browser verification for those features remain pending. Full browse acceptance and live Discover Movies verification under AC-43 remain open.
