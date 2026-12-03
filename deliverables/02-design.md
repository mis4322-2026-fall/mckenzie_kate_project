# Movie Finder — System Design

## 1. Design baseline

**Student:** Kate McKenzie · **Proposal:** [01-proposal.md](01-proposal.md), November 11, 2026.

The December 3 implementation includes public Home with a rotating TMDb backdrop, registration and Django session authentication, a protected dashboard, popular movies, title search, Browse by Genre, movie details, related recommendations, Movie Roulette, and private watchlists. SQLite stores accounts, sessions, and saved movie entries. See the [build log](04-build-log.md) and [final audit](05-delivery.md) for verification against the submitted proposal.

Movie Finder helps users choose movies and save them to private watchlists. **Scope change:** TMDb replaces the original CSV/local movie catalog. SQLite stores accounts and saved entries. Genre browsing matches ALL selected genres. Registration, popular movies, posters and watchlists are required. Rating/runtime/year filters, trailers, streaming, personal ratings and custom/personalized recommendations are excluded.

Retain active FR-01, FR-03, FR-04, FR-06, FR-08, FR-09, FR-10, FR-11, FR-12, FR-16 and FR-17. FR-07 remains Later for TV shows/interface polish. FR-02, FR-05 and FR-13–FR-15 remain retired; IDs are not reused.

## 2. System context

### Movie Finder — System Architecture

```mermaid
flowchart LR
    Browser["Browser<br/>HTML, CSS, Django templates and JavaScript"]
    Django["Django backend<br/>URLs, views and forms<br/>Authentication and session checks"]
    TMDb["TMDb API<br/>Popular movies, search, genres, details,<br/>ratings, recommendations and poster references"]
    Cache[("Django cache<br/>Genre catalog (24 hours)<br/>Popular and roulette pages (5 minutes)")]
    SQLite[("SQLite database<br/>Users, sessions and private watchlists<br/>Saved TMDb IDs and title snapshots")]

    Browser -->|"Page, form and spin requests"| Django
    Django -->|"Rendered HTML, spin JSON and errors"| Browser
    Django -->|"Authenticated API requests"| TMDb
    TMDb -->|"Movie data or API errors"| Django
    Django -->|"Read and refresh genres and movie pages"| Cache
    Cache -->|"Cached genres and movie pages"| Django
    Django -->|"Account and watchlist queries"| SQLite
    SQLite -->|"Account, session and saved-entry records"| Django

    classDef frontend fill:#eff6ff,stroke:#2563eb,color:#172554;
    classDef backend fill:#ecfdf5,stroke:#15803d,color:#14532d;
    classDef external fill:#faf5ff,stroke:#7e22ce,color:#581c87;
    classDef database fill:#fff7ed,stroke:#c2410c,color:#7c2d12;
    class Browser frontend;
    class Django backend;
    class TMDb external;
    class Cache,SQLite database;
```

Django checks requests/login and returns HTML/CSS pages. TMDb supplies movies and posters; SQLite stores accounts, sessions and private watchlists. Saved titles remain available during API outages, but discovery may not.

## 3. Data model

### Movie Finder — Data Model (ERD)

```mermaid
erDiagram
    USER ||--o{ WATCHLIST_ENTRY : owns

    USER {
        int id PK "Django account ID"
        string username UK "Unique username"
        string password "Django-managed password hash"
        boolean is_active
        boolean is_staff
        boolean is_superuser
    }

    WATCHLIST_ENTRY {
        int id PK "Saved-entry ID"
        int user_id FK "USER.id; owner; CASCADE on user deletion"
        int tmdb_movie_id "Positive external ID; unique together with user_id"
        string title_snapshot "Required; maximum 500 characters"
        datetime saved_at "Automatic saved timestamp"
    }

    %% Each entry belongs to exactly one user; a user can have zero or many entries.
    %% Database constraint: UNIQUE(user_id, tmdb_movie_id), not uniqueness of either field alone.
```

One user owns many saved entries; each entry belongs to one user. Movies remain in TMDb, not a local movie table.

| Entity | Field | Django field type | Required / Default | Validation | Relationship / Deletion rule |
|---|---|---|---|---|---|
| User | id, username | Built-in ID, CharField | Required/automatic ID | Unique | Owns entries |
| User | password | Built-in CharField | Required | Django hash/validators | Never plain text |
| User | active/staff/superuser flags | Built-in BooleanFields | Django defaults | Permission checks | Admin access |
| WatchlistEntry | id | BigAutoField | Automatic | Unique | Entry ID |
| WatchlistEntry | user | ForeignKey | Required | Current user | CASCADE on user deletion |
| WatchlistEntry | tmdb_movie_id | PositiveIntegerField | Required | Unique with user; valid movie | External ID |
| WatchlistEntry | title_snapshot | CharField(500) | Required | Nonblank | Readable during outages |
| WatchlistEntry | saved_at | DateTimeField | Automatic timestamp | Server-set | Removed with entry |

The unique user/movie pair prevents duplicate saves. Removing one save affects neither other users nor TMDb.

## 4. Pages and actions

Welcome, registration and login are public; all other pages require login. GET reads data. Account and watchlist changes use POST with Django's CSRF protection against forged submissions.

| Requirement ID | Page / URL | User action / HTTP method | Input and validation | Result / Template |
|---|---|---|---|---|
| FR-17 | `/` | GET welcome | None | `welcome.html`; account links |
| FR-08, FR-04 | `/accounts/register/` | GET/POST register | Unique username; valid matching passwords | `registration/register.html`; errors or automatic login/dashboard |
| FR-01, FR-04, FR-09 | `/accounts/login/` | GET/POST login | Valid credentials | `registration/login.html`; dashboard/error |
| FR-01 | `/accounts/logout/` | POST logout | Session/CSRF | Welcome; session ended |
| FR-09, FR-12 | `/dashboard/` | GET popular movies | API response | Shared `welcome.html`; cards, title search, and My Watchlist in the authenticated header |
| FR-01, FR-10, FR-04, FR-12 | `/movies/search/?q=...&page=...` | GET search from authenticated header | Trimmed title, 1–200 characters; optional page 1–500 | `movies/search.html`; poster grid, paginated results or message |
| FR-16, FR-04 | `/movies/browse/?genre=...` | GET browse | Repeated `genre` values; validate every ID against the cached TMDb catalog; ALL matching | `movies/browse.html`; results/message |
| FR-01, FR-11, FR-04 | `/movies/roulette/spin/` | Asynchronous GET from Home | Signed-in session; optional positive previous TMDb ID | JSON with selected movie and reel posters, or an error for the section |
| FR-01, FR-03, FR-10, FR-12 | `/movies/<tmdb_id>/` | GET details and related movies | Valid TMDb movie ID | `movies/detail.html`; detail fields, inline recommendations, and a watchlist bookmark |
| FR-06, FR-01 | `/watchlist/` | GET saved movies | Current owner only | `watchlist/list.html` |
| FR-06, FR-04 | `/watchlist/add/` | POST save | CSRF; server-valid movie/title | JSON with removal URL/error for the details bookmark, or HTML redirect/error for regular forms |
| FR-06, FR-01 | `/watchlist/<entry_id>/remove/` | POST remove | CSRF; entry belongs to user | JSON saved-state update from details, redirect from regular forms, or not-found |

Forms have clear labels/errors, templates display text safely, and pages provide home navigation. Posters use placeholders when missing; all movie pages handle API failures.

## 5. Main user flow

### Movie Finder — Main User Flow

```mermaid
flowchart TD
    subgraph Access["1. Account access"]
        WF_start(["START — Open Movie Finder"])
        WF_welcome["Public Welcome Page"]
        WF_account{"Log in or create account?"}
        WF_login["Log In"]
        WF_register["Create Account"]
        WF_validate["Django validates submitted information"]
        WF_valid{"Information valid?"}
        WF_error["Show form error<br/>Retry selected account form"]
        WF_session["Authenticate user<br/>Create Django session"]

        WF_start --> WF_welcome --> WF_account
        WF_account -->|"Log in"| WF_login
        WF_account -->|"Create account"| WF_register
        WF_login --> WF_validate
        WF_register --> WF_validate
        WF_validate --> WF_valid
        WF_valid -->|"No"| WF_error
        WF_valid -->|"Yes"| WF_session
    end

    WF_home["Protected dashboard<br/>Popular movies"]
    WF_choice{"Choose an action"}
    WF_session --> WF_home --> WF_choice

    subgraph Discovery["2. Movie discovery and details"]
        WF_search["Search Movies from header<br/>Enter full or partial title"]
        WF_browse["Browse Genres<br/>Update selection automatically"]
        WF_genres["Read official genre catalog<br/>Refresh from TMDb on cache miss"]
        WF_genre_valid{"Catalog available<br/>and every ID valid?"}
        WF_genre_error["Show selection or service error<br/>Allow retry"]
        WF_all["Discover with ALL selected genres"]
        WF_random["Movie Roulette on Home<br/>Spin the Wheel"]
        WF_pick["Sample TMDb Discover Movies pages<br/>Choose one eligible movie"]
        WF_reel["Center the selected poster<br/>Show its summary on Home"]
        WF_spin_error["Show a retry message on Home"]
        WF_request["Django retrieves movies from TMDb"]
        WF_found{"Request succeeds<br/>and results available?"}
        WF_missing["Helpful error or no-results message<br/>Retry or return home"]
        WF_results["Show results<br/>Select a movie"]
        WF_details["Movie Details<br/>Poster or placeholder, title,<br/>genres, rating and description"]
        WF_next{"Choose next action"}
        WF_save["Save to my watchlist<br/>Prevent duplicate saves"]
        WF_related["You Might Also Like below details<br/>Open another movie when available"]
        WF_back(["Return to dashboard"])

        WF_search --> WF_request
        WF_browse --> WF_genres --> WF_genre_valid
        WF_genre_valid -->|"No"| WF_genre_error
        WF_genre_valid -->|"Yes"| WF_all --> WF_request
        WF_random --> WF_pick
        WF_pick -->|Eligible movie| WF_reel
        WF_pick -->|Empty or unavailable| WF_spin_error
        WF_reel -->|Spin Again| WF_random
        WF_reel -->|View Movie Details| WF_details
        WF_spin_error -->|Retry| WF_random
        WF_request --> WF_found
        WF_found -->|"No"| WF_missing
        WF_found -->|"Yes"| WF_results
        WF_results --> WF_details --> WF_next
        WF_next -->|"Save movie"| WF_save
        WF_details --> WF_related
        WF_next -->|"Home"| WF_back
    end

    subgraph Watchlist["3. Private watchlist"]
        WF_watch["My Watchlist<br/>Only my SQLite entries"]
        WF_wa{"Choose saved-movie action"}
        WF_open(["Open Movie Details"])
        WF_remove["Remove only my saved entry<br/>Show updated or empty list"]
        WF_watch --> WF_wa
        WF_wa -->|"Open"| WF_open
        WF_wa -->|"Remove"| WF_remove
    end

    WF_logout["Log Out<br/>End Django session"]
    WF_end(["Public welcome or login<br/>Protected access requires sign-in again"])
    WF_choice -->|"Title search"| WF_search
    WF_choice -->|"Genre browsing"| WF_browse
    WF_choice -->|"Random discovery"| WF_random
    WF_choice -->|"My Watchlist"| WF_watch
    WF_choice -->|"Log out"| WF_logout
    WF_logout --> WF_end

    %% Retry, home, details, and recommendation labels are continuation points.
    %% They avoid long return arrows; every protected request still checks login and ownership.
    classDef process fill:#eff6ff,stroke:#2563eb,color:#172554;
    classDef decision fill:#f8fafc,stroke:#475569,color:#0f172a;
    classDef error fill:#fff7ed,stroke:#c2410c,color:#7c2d12;
    classDef key fill:#ecfdf5,stroke:#15803d,color:#14532d;
    class WF_login,WF_register,WF_validate,WF_welcome,WF_search,WF_browse,WF_genres,WF_all,WF_random,WF_request,WF_results,WF_details,WF_save,WF_related,WF_pick,WF_reel,WF_watch,WF_remove,WF_logout process;
    class WF_account,WF_valid,WF_choice,WF_genre_valid,WF_found,WF_next,WF_wa decision;
    class WF_genre_error,WF_error,WF_missing,WF_spin_error error;
    class WF_start,WF_session,WF_home,WF_end,WF_open,WF_back key;
```

Login/registration leads to the dashboard. Users discover movies, open details, save/remove entries or log out. Error paths allow retry; rounded continuation nodes avoid crossing return arrows.

## 6. Access and login

| Role | Allowed actions | Ownership / Access restriction |
|---|---|---|
| Visitor | Welcome/register/login | No protected pages |
| Signed-in user | Movie discovery and own watchlist | Only their saved entries |
| Active staff with model permissions | Django Admin according to assigned permissions | Watchlist admin shows only the staff member’s own entries; add and edit are disabled; deletion requires permission |
| Active superuser | Django Admin user/group management and own watchlist records | Watchlist admin still filters to the signed-in owner, disables add/edit, and allows deletion of own entries |

The public registration page uses Django’s `UserCreationForm` for username, password and password confirmation. Django rejects invalid submissions before saving, hashes passwords and automatically starts a session for the new ordinary user. The session opens the protected dashboard. Existing users can sign in with Django’s login view. The database enforces username uniqueness.

Every protected view checks login, even for direct URLs. Watchlist queries use `request.user`, not a submitted owner. Only owner-checked POST requests save/remove entries; GET cannot change them. POST logout ends the session, so protected pages require login again.

Create ordinary fictional accounts through the registration page or the optional interactive demo-user command. Registered users receive no admin privileges. Keep credentials/database files out of Git. Admin login alone does not satisfy the required user-facing login and protected dashboard.

## 7. Integrations and configuration

| Dependency / API | Purpose | Official documentation | Environment variable names | Failure / Sample-data fallback |
|---|---|---|---|---|
| Python/Django | Backend/pages/authentication | [Django](https://docs.djangoproject.com/en/stable/), [Python](https://docs.python.org/3/) | `DJANGO_SECRET_KEY`; local debug/host settings if used | Accounts work without TMDb |
| SQLite | Accounts/sessions/watchlists | [SQLite notes](https://docs.djangoproject.com/en/stable/ref/databases/#sqlite-notes) | None required | Saved titles remain local |
| TMDb/images | Popular/search/genres/details/related movies/posters | [API](https://developer.themoviedb.org/docs/getting-started), [Authentication](https://developer.themoviedb.org/docs/authentication-application), [Images](https://developer.themoviedb.org/docs/image-basics) | `TMDB_READ_ACCESS_TOKEN` | 10-second timeout, helpful errors, placeholders; fictional test responses |

When a user searches or browses, the Django view validates the input and sends an HTTPS request through a shared TMDb helper. The helper reads the response, and the view passes movie information to a template. The browser receives a finished page, not the API credentials. Requests cover popular movies, title search, genres, details, recommendations and poster information.

### Genre catalog and validation

The backend calls the existing TMDb service for the official movie genre IDs and names. Django caches the catalog by language for 24 hours (86,400 seconds) using the local development server's in-memory cache. The first access after expiry, restart or eviction fetches the current catalog and starts a new 24-hour period. Each server process has its own cache. [TMDb Movie Genre List](https://developer.themoviedb.org/reference/genre-movie-list)

The browse view reads repeated query parameters such as `?genre=35&genre=10751` and passes the values to the backend validator. An empty selection shows popular movies. Django checks every submitted value against the official cached IDs and rejects the entire selection if any ID is invalid. Valid values become integers, and duplicate IDs are removed.

The backend sends validated IDs to Discover Movies as a comma-separated `with_genres` filter. TMDb treats commas as AND. Django also checks that every returned movie's genre list contains all selected IDs. [TMDb Discover Movies](https://developer.themoviedb.org/reference/discover-movie)

Home uses the first popular movie with a usable backdrop and displays up to six popular movies in TMDb order. Popular responses are cached by language and page for five minutes. Home is public, and the existing post-login landing route renders the same page with authenticated navigation. Browse and movie details require sign-in.

On Browse by Genre, each toggle and Clear All request page one asynchronously. The browser cancels the previous request and checks the active request before applying results. The first results page shows up to 20 movies in a responsive poster grid. Load More requests the next page with the same validated genre selection or popular list and appends previously unseen TMDb movie IDs. Django uses the provider's page count, capped at 500, to show or hide the next-page link. A card opens a protected details page by TMDb ID. Home, Browse and details include TMDb credits.

A fresh cache entry supports validation during a catalog outage. If the cache needs refreshing and TMDb fails or returns an unusable catalog, Django reports that genres are temporarily unavailable and stops before discovery. The next access retries the fetch. Successful discovery with zero matches returns an empty list. Discovery failures return a separate temporary-unavailability message.

The TMDb service sends `TMDB_READ_ACCESS_TOKEN` in the server-side HTTPS Authorization header. Django loads the token and optional `DJANGO_SECRET_KEY` from the environment or an ignored local `.env` file. Setup is documented in the [README](../README.md#configuration).

The TMDb connection uses a 10-second socket timeout. Empty movie lists produce a no-results message. Timeouts, denied access, and malformed responses show a service error. Movie details show a separate not-found message for HTTP 404. Missing posters use placeholders, and missing ratings or descriptions are labeled unavailable. The watchlist keeps saved titles readable from SQLite during an outage and validates a movie before saving it.

### Movie Roulette on Home

Movie Roulette sits below Popular Movies and above Explore by Genre. Its initial poster row uses up to five eligible movies from the cached popular response. Signed-out visitors see a sign-in link that returns them to the section after login. Home retains the approved headline and section layout. JavaScript cross-fades eligible popular-movie backdrops and links the displayed title to its details. Hover and focus within the hero pause rotation. Reduced-motion preference holds the backdrop still. The rotation has no persistent on-page pause control. The shared skip link moves keyboard focus to the main landmark.

For each authenticated spin, Django uses the cached genre catalog to sample two distinct genre IDs and two distinct page numbers from 1–5. It requests one Discover Movies page per genre, with adult movies excluded and the primary release date limited to today. Django verifies adult flags and release dates, deduplicates TMDb IDs, and removes the previous movie ID supplied by the browser. It caches discovery pages for five minutes by date, genre and page. The selected movie and surrounding posters come from this sampled pool. Empty pools and TMDb failures produce retry messages.

The browser sends one asynchronous request at a time. It positions the returned movie at the center of the reel after a 2.5-second deceleration, or immediately after the response when the browser requests reduced motion. The same result supplies the inline title, release year, rating, genres, description and details link. The browser keeps the previous ID in memory for the current page visit. Database tables are unnecessary for spins.

### Title search and recommendations

The authenticated header submits a title by GET to Django. Django validates the title and page before calling TMDb’s `/3/search/movie`. The results reuse the Browse by Genre poster grid and display TMDb’s match order, using movie IDs in card links and release years to help distinguish identical titles. Next and Previous carry the query between pages, up to TMDb’s page limit. Search-origin details links carry the query and page for the return link. [TMDb Movie Search](https://developer.themoviedb.org/reference/search-movie)

After Django loads the selected movie’s details, it requests the first page from `/3/movie/{movie_id}/recommendations`. It removes the selected ID and duplicate IDs, then renders the remaining cards beneath the details in TMDb order. Empty and failed recommendations each have their own message, and the details return normally in either case. The protected details route replaces the separate recommendations page anticipated in an earlier design. Search and recommendations were delivered together after Browse by Genre and Movie Roulette, completing the corresponding parts of INC-03 and INC-04. [TMDb Movie Recommendations](https://developer.themoviedb.org/reference/movie-recommendations)

### Personal Watchlist and authenticated navigation (INC-06)

The authenticated header places My Watchlist between Browse by Genre and title search, with Log Out at the far right. Movie details query the signed-in user's saved entry and show a bookmark beside the rating. JavaScript submits the same CSRF-protected forms as regular page navigation and updates the bookmark from the POST response. The add view validates the TMDb ID and fetches the title server-side before creating a row. An existing row can satisfy a repeat save during an outage. The SQLite unique constraint enforces one row per user and movie.

The watchlist reads only the signed-in user's entries, newest first. It uses the shared movie grid and poster fallback. If a TMDb details lookup fails, it renders the stored title and retains the details link and owner-scoped Remove action. Removal from the list returns to the refreshed page and count. Removing a saved movie never requires TMDb.

## 8. Outputs and business rules

Fictional examples: A has Comedy; B has Comedy/Family; C has Mystery.

| Requirement ID | Output / Rule | Calculation or format | Example |
|---|---|---|---|
| FR-09 | Popular movies | Display TMDb's popular list in provider order, removing duplicate movie IDs. Popularity and numeric rating are separate values. | A/B/B becomes A/B |
| FR-10 | Title search | Trim and validate the submitted title, then use TMDb's matching results. Select by movie ID because different movies can share a title. | Two same-title movies with different IDs remain selectable |
| FR-16 | ALL-selected genres | An empty selection shows popular movies. Every selected genre must be valid and present in each result; selecting more genres narrows the matches rather than combining unrelated results. | Comedy: A/B; Comedy + Family: B |
| FR-10 | Recommendations | Ask TMDb for recommendations for the selected ID. Preserve provider order, excluding the original movie and repeated IDs. No local storyline or user-history scoring. | For A, related A/B/B/C becomes B/C |
| FR-11 | Movie Roulette | Choose one movie randomly from the unique, eligible movies on sampled TMDb Discover Movies pages. Spin Again excludes the previous movie in the current page visit. | With candidates A/B/C and A as the previous result, select B or C |
| FR-03, FR-12 | Movie details | Show poster/placeholder, title, genres, numeric rating with its verified scale, and description on a separate page. Never invent missing information. | Missing rating says unavailable |
| FR-06 | Private watchlist | Save a validated TMDb ID/title under the signed-in user's account. Enforce one entry per user/movie; list newest first. Owner-checked POST removal affects only that entry. Entries survive restart. | Saving twice leaves one entry; another user's save is unchanged |
| FR-04 | Helpful messages | Distinguish invalid input, empty matches, missing information and service failures so the user knows whether to change the search or retry later. | Failed API request is not “no matches” |

## 9. Build increments

The table retains the original increment IDs. Actual delivery proceeded from the authentication foundation to Browse by Genre and Movie Roulette, then to title search and inline recommendations, watchlists, and registration. The inline recommendations, shared Home/dashboard template, cross-fading hero and asynchronous details bookmark are implementation differences from the submitted design. The proposal’s original requirements remain in the proposal.

| Increment ID | Demonstrable outcome | Requirement IDs | Data / Pages needed | Acceptance criterion IDs |
|---|---|---|---|---|
| INC-01 | Django/SQLite login foundation | FR-01, FR-17; foundation FR-09 | Welcome/login/protected dashboard/logout | AC-02, AC-04, AC-42; foundation AC-01, AC-03 |
| INC-02 | Registration/automatic login | FR-08, FR-17, FR-04 | Form/session/layout | AC-15, AC-16, AC-42 |
| INC-03 | Popular/search/details/posters | FR-09, FR-10, FR-03, FR-12, FR-04, FR-01 | API helper/cards/details | AC-01, AC-20, AC-23, AC-28, AC-41; portions AC-07, AC-08, AC-17, AC-40, AC-43 |
| INC-06 | Private watchlists | FR-06, FR-01, FR-03, FR-04, FR-09 | Model/migration/save/list/remove | AC-37–AC-39; watchlist portions AC-03, AC-07, AC-17, AC-40 |
| INC-04 | Genres/recommendations | FR-16, FR-10, FR-03, FR-12, FR-04, FR-01 | Genre catalog cache, backend validation and ALL matching, then browse/related pages | AC-19, AC-21, AC-33–AC-36; portions AC-07, AC-08, AC-40, AC-43 |
| INC-05 | Movie Roulette on Home | FR-11, FR-03, FR-04, FR-01 | Authenticated spin endpoint, poster animation, inline summary and details link | AC-24–AC-27; portions AC-07, AC-40, AC-43 |

**November 18:** Complete INC-01 before movie features. Prove valid login, invalid-login rejection, protected access, anonymous denial/redirect and logout ending access. Required screenshots: sign-in, protected page after login, and restricted access after logout. Use a runnable Django/SQLite project, not admin login alone.

**Later targets:** Registration/API details November 22; watchlists November 24; genres/recommendations November 27; random discovery November 30. Complete full shared criteria by December 3; reserve December 4–7 for fixes and the video. API access is needed before INC-03.

## 10. Verification and delivery plan

Use fictional accounts and controlled API responses for repeatable Django tests. Browser checks confirm visible behavior; a separate live check confirms TMDb access. Record actual outcomes in the build log.

| Criterion ID | Sample input / Setup | Action | Expected result | Verification method |
|---|---|---|---|---|
| AC-01, AC-02, AC-03, AC-04, AC-27, AC-42 | Valid/invalid accounts; anonymous visitor | Log in, request every protected route directly, log out/revisit, open welcome | Valid dashboard access; invalid/anonymous requests denied; logout ends session; welcome stays public | Django access/session tests and browser sequence; full dashboard checked after movie features |
| AC-15, AC-16 | Unused/duplicate username; matching, mismatched or rejected passwords | Register | Valid registration creates one account and automatically opens authenticated dashboard; invalid forms create none | Form, account-count and session tests |
| AC-07, AC-17, AC-28, AC-41 | Popular/detail responses; absent/failed poster, missing fields or movie ID | Follow dashboard navigation and all detail entry paths | Required fields and links work; placeholders or honest unavailable/not-found messages appear | View/template tests plus browser image-load and navigation checks |
| AC-08, AC-20, AC-21 | Blank/unknown title; empty search, browse or related response | Submit requests | Blank input rejected before API call; appropriate no-results message; original details still accessible when recommendations are empty | Mocked form/view tests checking messages and calls |
| AC-19, AC-23, AC-36 | Same-title IDs; recommendation A/B/B for selected A | Select each match and request related movies | Selected ID used; B appears once; A excluded; recommendations come from TMDb | Mocked request/result assertions and browser sequence |
| AC-24, AC-25, AC-26 | Several eligible candidates, the previous pick alone, and an empty set | Spin twice on Home; retry an empty result | The centered ID, summary and details URL agree; the previous ID is excluded; an empty pool shows a retry message | Django candidate tests and Chrome animation, repeat and alignment checks |
| AC-33, AC-34, AC-35 | Comedy; Comedy + Family; empty/invalid IDs | Browse each selection | A/B for Comedy, only B for both; invalid submission rejected before the discovery API call | Validation, request-parameter and result tests; confirm live ALL semantics in AC-43 |
| AC-37, AC-38, AC-39 | Two users independently save B | Save twice, restart, attempt cross-user access/removal, remove own entry, try GET mutation | One persistent save per user/movie; only owner's entry visible/removable; GET cannot mutate | Database/ownership/CSRF tests and same-database restart check |
| AC-35, AC-40 (genre catalog) | Cached official catalog, elapsed 24 hours, and a failed refresh | Validate selections before and after expiry, then retry after failure | Fresh entries are reused; expired entries refresh on demand; failures produce a retry message | Django cache tests with simulated time and controlled API responses |
| AC-40 | Timeout, authorization error, rate limit or malformed response; saved title exists | Request affected movie features and watchlist | Helpful service error without secrets; saved titles remain visible | Mocked failure tests; distinguish failure from empty data |
| AC-43 | Secure, permitted TMDb setup | Live popular, search, details, recommendations and ALL-genres requests | Real responses render or honestly show empty data; endpoint behavior and attribution recorded | Separate live integration checklist; fictional responses cannot satisfy this check |

Run Django system/migration/feature checks and record actual results. Sample responses do not prove live access; keep secrets out of evidence.

**December 7 video:** Show welcome/accounts/dashboard (FR-17, FR-08, FR-01, FR-09), search/details/recommendations/posters (FR-10, FR-03, FR-12), ALL genres (FR-16), Movie Roulette (FR-11), private saves/removal/persistence (FR-06), an error (FR-04), and logout/protected access. Explain the diagrams and design choices. Supporting tests cover edge cases. Label simulated errors; record timestamps/link. Hosting is not required.

## 11. Decisions, risks, and student explanation

| Decision / Open risk | Reason or response |
|---|---|
| Django | Built-in forms, templates, authentication and database tools keep the full-stack application in one Python project. This avoids a separate frontend framework or custom login system. |
| SQLite | A local database file is sufficient for course accounts and watchlists and does not require running another database server. User relationships and uniqueness rules support private, persistent saves. |
| TMDb | Supplies movie information, posters and recommendations without preparing a CSV catalog or writing a ranking algorithm. The tradeoff is dependence on external access and changing data. |
| API access and terms | Before API work, use [TMDb documentation](https://developer.themoviedb.org/docs/getting-started) to confirm credentials, costs, limits, attribution, image use and permitted title storage. If access is blocked, discuss the scope rather than silently change the source. |
| Missing or changing information | Confirm rating scale; use timeouts/placeholders. TMDb documents comma-separated genre IDs for ALL matching. Stable sample-response tests check local behavior; AC-43 checks live integration separately. |
| Watchlist privacy and duplicates | Set ownership from the session, filter queries by user, enforce unique saves and test access with two accounts. |
| Schedule and review | Finish the November 18 foundation first; keep later features within the six increments. Confirm compatible Python/Django versions, inspect GitHub diagrams and record instructor feedback. No removed feature is restored. |

**Student explanation — draft to personalize:** A search goes from the browser to a Django view, which checks login/input and asks TMDb for movies. A template displays the response. SQLite links each saved movie ID/title to its user's account, so authentication keeps watchlists private. Django's forms, templates and login tools fit a Python course project; SQLite provides persistence without another database service. TMDb supplies movie information instead of a CSV catalog.

Before submitting, personalize this explanation and review the diagrams. API access/terms and instructor review remain open.
