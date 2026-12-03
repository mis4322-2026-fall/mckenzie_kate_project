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

## INC-04: Browse by Genre review checkpoint

### Requirements

Implement the Browse by Genre portion of FR-16, protected access (FR-01), movie details and posters (FR-03 and FR-12), and helpful error states (FR-04). This checkpoint covers AC-21 and AC-33 through AC-35 for genre browsing, with related evidence for AC-07, AC-08, AC-40 and AC-43.

### Changes

Home and the signed-in landing route share a cinematic layout with a live TMDb backdrop, up to six popular movie cards, and links to preselected genres. Home cards open the protected details page by TMDb ID. Home, Browse by Genre, and details display TMDb attribution. Popular pages use a five-minute cache and the official genre catalog uses its existing 24-hour cache.

Browse starts with popular movies. Selecting or deselecting a genre or using Clear All requests page one in the background. JavaScript cancels the previous request and checks whether a response is still current before showing its results. Django validates submitted IDs, sends their comma-separated AND filter to TMDb, and checks every discovery result for all selected IDs. Load More appends unseen movie IDs for the active filters or the popular list, up to TMDb's 500-page request limit. The SQLite schema is unchanged.

### How to run and demonstrate

Run `.venv/bin/python manage.py runserver` with the TMDb token configured. Open `http://127.0.0.1:8000/` and sign in with your existing account. Open a popular movie, return to Home, and select **Comedy** from **Explore by Genre**. Add **Family** and use **Load More**. Deselect Family, then use **Clear All** and check that the first page of popular movies returns. Enter `/movies/browse/?genre=99999` to demonstrate the invalid-ID error.

### Checks and actual results

December 2, 2026.

| Check | Actual result |
|---|---|
| Live genre catalog | Authenticated HTTP 200 with 19 official movie genres. |
| Live Discover Movies | Authenticated HTTP 200 for Comedy (35), page 1, and Comedy + Family (35, 10751), pages 1 and 2. Each response contained 20 movies. All 60 records in the raw API responses contained every requested genre ID. |
| Live Movie Details | Authenticated HTTP 200 for Monsters, Inc. (585), the first movie from the live combined search's second page. Its genres included both Comedy and Family. |
| Django automated suite | All 26 tests passed, including the 17 existing tests and nine new tests covering signed-in navigation, anonymous restrictions, single and multiple selections, page sizing and boundaries, duplicate IDs, invalid input, empty results, failure messages, movie details and missing information, and server-side credential handling. |
| Earlier Chrome check with controlled responses | Passed genre toggle and retention checks. Load More showed a retry message for a failed fetch, appended the new movie on retry, skipped the duplicate from the next page, and hid after the final page. |
| Django and repository checks | System check found no issues. Migration consistency reported no changes. The applied-migrations check, dependency check and `git diff --check` passed. |
| Attribution | Verified TMDb's required notice and downloaded its approved short blue logo. The notice and logo appear in the credits on Browse by Genre and movie details. [TMDb API FAQ](https://developer.themoviedb.org/docs/faq) · [Logos and Attribution](https://www.themoviedb.org/about/logos-attribution) |
| Redesigned homepage and browse in headless Chrome | Live TMDb backdrop and poster loaded. Six popular cards rendered and a card opened real details. The Comedy tile preselected the filter. Adding Family updated in place. Load More appended unique movies. Clear All restored popular page one even after a delayed older response completed. Home and Browse had no horizontal overflow at a 390px viewport. |
| Redesign automated checks | All 26 tests passed. Updated coverage includes the homepage backdrop, popular cards, cache reuse, default popular pagination, and existing authentication, validation, and error paths. Django check, migration consistency, pip check, and diff check passed. |


### Student explanation

Pending. Explain how the browser sends repeated genre values, how Django uses the cached catalog to validate them, and how the comma-separated filter and server-side genre check enforce ALL matching. Describe how Load More identifies duplicates and how movie details use the same server-side TMDb connection.

### Open issues

The user reviewed and approved the revised design locally on December 2, 2026. AC-43 evidence here covers the live popular, genre catalog, Discover Movies, and details endpoints. Recommendations and Surprise Me remain future increments.

## INC-05: Movie Roulette on Home

### Requirements

FR-11 adds random movie discovery to Home. FR-01 protects the spin endpoint, FR-03 provides the existing details destination, and FR-04 covers empty results and failures. The increment exercises AC-24 through AC-27 and the roulette portions of AC-07, AC-28, AC-40 and AC-43.

### Changes

Movie Roulette appears between Popular Movies and Explore by Genre. The hero retains the backdrop and headline, with the duplicate genre button removed. The spin endpoint uses the cached TMDb genre catalog and Discover Movies pages to choose from released, non-adult movies. Each spin samples two distinct genre IDs and two distinct page numbers between 1 and 5. Django excludes the previous result supplied by the browser and returns the selected movie with posters for the reel. JavaScript slows the reel to the selected poster, then displays the corresponding summary and details link. A spin can be retried after an empty response or service failure. The feature uses existing Django sessions and needs no new database tables.

### How to run and demonstrate

1. Configure TMDb as described in the README and run `.venv/bin/python manage.py runserver`.
2. Visit `http://127.0.0.1:8000/` signed out. Scroll below Popular Movies and use **Log in to spin**.
3. Select **Spin the Wheel** and compare the centered poster to the title in the summary. Choose **Spin Again**, then **View Movie Details**.
4. Resize to a phone width and repeat. Log out, then request `/movies/roulette/spin/` directly to demonstrate the login redirect.

### Checks and actual results

| Check | Result on December 2, 2026 |
|---|---|
| Django checks and migrations | System check passed; migration consistency check reported no changes. |
| All automated Django tests | 30 passed, including four new roulette tests. Covered page placement, authentication, input validation, sampling parameters, filtering, duplicate IDs, repeat exclusion, empty responses, and TMDb errors. |
| Live TMDb integration | The connectivity command returned HTTP 200 for 19 genres and 20 popular movies. Chrome completed two consecutive live roulette spins, selecting Seven Samurai and Lupin the Third: Island of Assassins. The winning image loaded from TMDb and the existing details view opened. |
| Chrome animation and responsiveness | Verified 2.5-second timing, faster early movement, center alignment within one pixel, and agreement between the centered poster ID, summary fields and details URL. A rapid double click issued one request. A second spin stayed on Home and landed on a different movie at 390 px with no page overflow. |
| Chrome fallbacks | Verified sign-in gating, direct anonymous redirect, expired-session sign-in action, and a simulated HTTP 503 with retry controls and the previous result still available. With reduced motion, a controlled response rendered immediately and a failed image used the poster placeholder. |

Final Deliverable 4 review on December 2, 2026. All 30 automated tests passed again. Django system checks, migration consistency, applied migrations, and dependency checks passed. The Chrome rerun verified live Home and details, genre selection and pagination, consecutive roulette spins, retry and session-expiry behavior, reduced motion, and 390 px layouts without horizontal overflow. The live TMDb command returned HTTP 200 for both endpoints. The credential review confirmed the configured secret values were absent from candidate files, `.env` and SQLite were ignored, and the bearer token stayed server-side in the automated details check.

### Student explanation

Explain how the authenticated browser request reaches Django, how Django filters the TMDb candidates, and why the centered poster, inline summary and details link refer to the same TMDb ID. Student explanation is pending review.

### Open issues

Kate approved the Movie Roulette functionality and website design for the Deliverable 4 checkpoint on December 2, 2026. Self-registration, title search, recommendations, and private watchlists remain planned. Trailers are outside the approved scope.

## INC-03 and INC-04: Title search and related movies

### Requirements

FR-10 and the search and recommendation portions of FR-01, FR-04, FR-09, and FR-12. This increment covers AC-19, AC-20, AC-21, AC-23, and AC-36, with evidence for the applicable portions of AC-01, AC-03, AC-07, AC-08, AC-17, AC-28, AC-40, AC-41, and AC-43.

### Changes

Signed-in pages, including Home, have a compact title search in the header. Django trims and validates the query, passes it to TMDb movie search, and shows one page of matching movie cards at a time. Search and return links preserve the query and page. The same title can appear on different cards and each links by its specific TMDb ID. Search reuses Browse by Genre’s poster grid and fallback behavior.

The protected details view asks TMDb for the first page of recommendations for the selected ID. Django keeps TMDb’s order, removes the selected movie and repeated IDs, and shows the rest below the details. A failed or empty recommendations response leaves the existing details available. This inline section replaces the separate recommendations page in the earlier system design. Search and recommendations were delivered together after Browse by Genre and Movie Roulette. The submitted proposal is unchanged.

### How to run and demonstrate

Configure TMDb and start the local server as described in the README. Sign in, search for **Batman**, and compare the release years and links for different movies with that title. Use **Next** and **Previous**, choose the 1989 movie, and open a card from **You Might Also Like**. Follow **Search Results** to return to the original query and page. Submit a blank title and a made-up title to show the two messages. Log out and revisit the search or a movie’s detail URL to show the login redirect.

### Checks and actual results

December 3, 2026. Before edits, local `main` had a clean working tree and GitHub `main` matched the Movie Roulette commit `640c68a`.

| Check | Actual result |
|---|---|
| Django automated suite | All 37 passed, including 7 new tests and updated details fixtures. Coverage includes full and partial titles, blank and unknown titles, same-title IDs, navigation, related cards, duplicate and original ID exclusion, empty recommendations, API failures, missing poster/year/rating, anonymous access and pagination. |
| Django and repository checks | System check found no issues, migration consistency found no changes, and the applied-migrations, dependency and diff checks passed. |
| Live TMDb and headless Chrome | TMDb returned 19 genres and 20 popular movies in the connectivity check. Chrome submitted partial `Batman` and full `Back to the Future` searches, distinguished identical Batman titles, navigated Next and Previous without losing the query, and opened Batman (1989, ID 268). A live recommendation poster loaded and opened its movie’s details. The return link restored the original search. |
| Browser validation and layout | Chrome verified the signed-out search redirect, blank-title prompt, live no-results message, broken-poster placeholder, and the two-column results grid at 390 px with no horizontal overflow. |
| Live Browse by Genre regression | The Comedy link preselected its filter, adding Family updated in place, Load More appended unique results, and Clear All restored popular page one even after a delayed response. Home and Browse had no horizontal overflow at 390 px. |
| Live Movie Roulette regression | Two spins selected different movies, the winning poster matched the title and details link, the image loaded, and details opened. Chrome also passed signed-out gating, simulated service failure and retry, reduced motion, broken images, and session expiry. |

### Student explanation

Pending. Explain how a title travels from the header to Django and TMDb, why the card carries a TMDb movie ID, and how the details page continues to display if the recommendations request fails.

### Open issues

Recommendations show the first TMDb response page, and search availability and match order depend on TMDb. Self-registration and private watchlists remain pending, including the related portions of AC-01 and AC-17. The submitted proposal retains those requirements.

## INC-06: Personal Watchlist and dashboard navigation

### Requirements

FR-06 and the remaining navigation portion of FR-09. Covers AC-37–AC-39 and the watchlist portions of AC-01, AC-03, AC-07, AC-17, and AC-40.

### Changes

Added an authenticated My Watchlist tab between Browse by Genre and title search. The movie-details bookmark sends an asynchronous POST and updates its label and pressed state. The separate list uses the shared poster grid and displays a count, an empty state, and a confirmed Remove action that returns to the refreshed list.

The SQLite migration adds a user foreign key, TMDb ID, saved title, timestamp, and unique user/movie constraint. Django verifies new saves against TMDb and scopes reads and removals to the signed-in user. The stored title remains available when TMDb cannot supply current details.

### How to run and demonstrate

Run `.venv/bin/python manage.py migrate` and `.venv/bin/python manage.py runserver`. Sign in, search for Batman, and select Save beside its rating. Open My Watchlist and confirm its card and count. Open the details again and check that the bookmark displays Saved. Return to the list, select Remove, and confirm the empty state and Discover movies link.

### Checks and actual results

- Before Watchlist work, all 37 tests passed. The approved Title Search and Related Movie Recommendations changes were pushed to `origin/main` in `83f5613`.
- Applied `movies.0001_initial` locally. Django system checks, migration consistency checks, and `git diff --check` passed.
- All 46 automated tests passed. The nine new tests cover save and removal, duplicates and the database constraint, persistence across sessions, saved-state rendering, two-user isolation, empty state, TMDb errors, missing or malformed posters, authentication, POST-only writes, and CSRF enforcement.
- Headless Chrome with live TMDb verified login, logout, in-place save and removal, saved state after reopening details, the list count and removal, the missing-poster fallback, and responsive layouts at 390 px and 320 px. It also checked Home, live title search, details and recommendations, genre filtering, and a Movie Roulette spin.
- A separate Django process read the saved row from the browser test's SQLite file. Browser checks used a temporary account and database.

### Student explanation

Student response pending. Explain how a click sends a CSRF-protected POST, how Django uses the signed-in user to find the correct SQLite row, and how the database prevents duplicate saves.

### Open issues

A long watchlist may take longer to load because it requests metadata for each saved movie. TMDb verification is required for new saves. Saved titles and removal remain available during outages. INC-06 passed local review and is included in the approved submission.

## INC-02: Registration and December 3 final audit

### Requirements

FR-08, FR-17 and the registration portion of FR-04. Covers AC-15, AC-16, and AC-42. The final pass also verifies the browser title, watchlist bookmark, keyboard skip link, and live AC-43 integration.

### Changes

The public welcome and login pages link to **Create Account**. The registration page uses the login page’s cinematic colors, poster backdrop and form panel, with a **Log In** link for returning users. Django validates username uniqueness and both password fields, applies the configured password validators, hashes the password and signs in the new ordinary user. Registration reuses Django’s existing user table. Invalid submissions leave the account count unchanged.

The movie-detail title now contains only the movie title and application name. The details scripts load once after main content. The shared skip link targets a focusable main landmark. The two account forms leave initial keyboard focus available for that link. The approved hero rotates with cross-fades, pauses during hover and focus, and respects reduced motion. The design now documents actual admin permissions, including owner-scoped watchlist access and the disabled add and edit actions.

### How to run and demonstrate

Run the migration and server commands in the [README](../README.md). On public Home, open **Create Account**. Submit a fictional username and confirmed password to demonstrate automatic dashboard access. Open **My Watchlist** and confirm the empty state. On a fresh visit press Tab, Enter, and Tab to check that **Skip to content** bypasses the header. Search for **Batman**, choose the 1989 result, then toggle **Save** and **Saved** while observing the browser tab title.

### Checks and actual results

| Check | December 3 result |
|---|---|
| Automated suite | 53 tests passed. Seven registration tests cover public links, successful creation, automatic login, hashing, populated dashboard, duplicate usernames, mismatched and weak passwords, missing fields, and CSRF. Existing watchlist tests cover SQLite uniqueness, persistence and ownership. |
| Django and dependencies | System check reported no issues. Migration consistency reported no changes. Applied-migration and dependency checks passed, including the existing watchlist migration. A fresh temporary SQLite database migrated successfully for Chrome. |
| Live Chrome registration | The public and login links opened registration. The registration page fit at 320 px. Duplicate username, password mismatch, weak password and missing fields displayed errors and created no accounts. Valid submission reached the populated dashboard. The new account had zero saved movies while the other account had a saved row. |
| Live Chrome title and bookmark | Batman (TMDb ID 268) displayed `Batman | Movie Finder` with one watchlist script. Save changed to Saved in place, persisted after reload, and changed back to Save in place when removed. The other user’s saved row remained. A separate Chrome rerun verified logout, persistence in a fresh Django process and after signing in again, list removal, the broken-poster fallback, mobile layout, and a live roulette spin. |
| Keyboard and motion | In Chrome, Tab revealed the skip link, Enter moved focus to main, and Tab moved to the username field past the header. The live hero rotated and changed its matching title link. Reduced motion held the same backdrop past the next scheduled rotation. |
| Credential security | The configured local TMDb token was absent from tracked and Git-visible files. Git ignores `.env`, SQLite and the virtual environment. An automated request check found the bearer token in the server request only. Registration stores a Django password hash. Chrome used fictional credentials and temporary account data. |

**AC-43 passed.** The live connectivity command returned HTTP 200 for the genre catalog (19 genres) and popular movies (20 films). Chrome displayed live popular cards, found Batman (1989, ID 268) by title, and rendered its details and related movie cards. Selecting Comedy and Family rendered 20 movies matching the live TMDb response. Raw Discover responses for Comedy and Comedy + Family returned HTTP 200. All 20 movies on each of the first two Comedy + Family pages included both IDs (35 and 10751) before Django’s own filtering. A separate live detail check returned Inside Out 2 (ID 1022789). Chrome confirmed the TMDb logo loaded and the attribution notice was present. The official sources previously checked for attribution remain listed under INC-04.

The [final audit and video outline](05-delivery.md) records all 12 active requirements and 29 acceptance criteria. All 11 Must requirements and all 29 criteria passed. FR-07 remains Later. The submitted proposal is retained as the requirements baseline.

### Student explanation

Pending. Explain how the registration POST reaches Django’s form, why the password is hashed before saving, and how the new session enables the dashboard while starting with zero watchlist entries.

### Open issues

The rotating hero lacks a persistent on-page pause action, including for touch-only use. Hover, keyboard focus within the hero and the system reduced-motion preference are available today. Keyboard and motion checks were targeted Chrome checks. No screen-reader or comprehensive accessibility audit was performed. TMDb remains necessary for live discovery and new saves. Registration and the final application changes passed local review. Video submission remains pending.
