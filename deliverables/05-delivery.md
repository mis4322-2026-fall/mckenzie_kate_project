# Movie Finder final audit and video outline

December 3, 2026. The audit covers all 12 active functional requirements and all 29 acceptance criteria in the submitted proposal. The 11 Must requirements passed. FR-07 remains Later. Five retired requirement IDs remain retired.

| Requirement | Status | Evidence |
|---|---|---|
| FR-01 | Pass | Valid and invalid login, direct protected access, CSRF-protected logout and watchlist ownership checks |
| FR-03 | Pass | Separate details page, ratings out of 10, poster, description and genres, with unavailable states |
| FR-04 | Pass | Registration validation, input and empty-result messages, missing movie and field fallbacks, and simulated TMDb failures |
| FR-06 | Pass | Save, reopen, deduplicate, remove and isolate private SQLite records |
| FR-07 | Later | TV-show discovery and additional polish remain optional |
| FR-08 | Pass | Built-in registration validation, hashed password, automatic session and dashboard redirect |
| FR-09 | Pass | Populated dashboard and access to search, genres, roulette, and My Watchlist |
| FR-10 | Pass | TMDb title matching, exact IDs and filtered related recommendations |
| FR-11 | Pass | Eligible released movies, centered matching result, repeat exclusion, and retry |
| FR-12 | Pass | Poster display, text alternatives and missing/broken-image placeholders |
| FR-16 | Pass | Single and multiple genres, ALL matching, and popular defaults |
| FR-17 | Pass | Public welcome with account and login links and protected discovery routes |

## Recording outline

1. Open Home while signed out. Explain that Movie Finder helps people choose a movie and keep a private list. Show the rotating backdrop, then use **Create Account**. Demonstrate one validation error and a successful account creation. Keep credentials out of the recording. Show the populated dashboard and a private empty watchlist.
2. Search **Batman**, choose the 1989 movie, and show the details, browser title, and a related movie. Return to the results. Browse Comedy, add Family, then clear the selection. Explain that Django validates genre IDs and asks TMDb for titles with both genres.
3. Spin Movie Roulette twice, compare each centered poster to its summary, and open its details. Explain the bounded sample and previous-result exclusion.
4. Save a movie, reopen its details, and visit **My Watchlist**. Log out and revisit a protected URL. Sign back in to show persistence, then remove the saved movie. Show a second fictional account’s empty watchlist if demonstrating isolation.
5. Describe the URL → Django view → TMDb or SQLite → template flow. Explain why Django handles passwords and why SQLite stores watchlist ownership. Mention the design changes, automatic rotation limitations, live TMDb dependency, and AI assistance with implementation, tests and documentation.

Setup and run commands are in the [README](../README.md). Live test results and limits are in the [build log](04-build-log.md). Video timestamps, link, submission status and student reflection are pending.

## Acceptance evidence and demonstration actions

“Automated” uses controlled responses or Django test clients. “Chrome” uses the local application. Earlier browser evidence is identified where it supplements the rerun.

| Requirement ID | Criterion ID | Demonstration action | Expected result and audit evidence | Design choice | Video timestamp | Status |
|---|---|---|---|---|---|---|
| FR-01, FR-09 | AC-01 | Log in with a fictional account | Automated login and populated dashboard checks. Live Chrome login and navigation rerun. | Django session; shared Home template | — | Pass |
| FR-01 | AC-02 | Submit invalid login | Automated error and protected-route denial | Django authentication form | — | Pass |
| FR-01 | AC-03 | Open protected routes signed out | Automated redirects for dashboard, browse, search, detail, spin and watchlist endpoints | Server-side login checks | — | Pass |
| FR-01 | AC-04 | Log out and revisit watchlist | Automated POST/CSRF checks and access denied afterwards; live Chrome logout | POST session termination | — | Pass |
| FR-03 | AC-07 | Open a movie from discovery or watchlist | Details fields verified by automated fixtures; live Batman details; roulette and watchlist link evidence in build log | Shared detail route keyed by TMDb ID | — | Pass |
| FR-04 | AC-08 | Search for a nonexistent title or use a controlled empty browse response | Automated empty messages with retry/navigation; earlier browser search empty state | Empty results handled separately from service errors | — | Pass |
| FR-08 | AC-15 | Register a fictional account | Automated hash, single row, session and dashboard checks; Chrome reached populated dashboard and empty watchlist | Built-in form and session authentication | — | Pass |
| FR-08 | AC-16 | Submit duplicate name, mismatch or weak password | Automated and Chrome errors; account count unchanged, including missing fields | Built-in uniqueness and password validators | — | Pass |
| FR-09 | AC-17 | Open the authenticated dashboard | Automated two-movie fixture and navigation; Chrome displayed live cards, search, roulette and watchlist | Six popular slots with shared header | — | Pass |
| FR-10 | AC-19 | Show related movies from a controlled duplicate response | Automated fixture renders B once and skips A | Deduplicate by TMDb ID | — | Pass |
| FR-04, FR-10 | AC-20 | Submit blank and unknown titles | Automated prompt and no-results message; earlier Chrome checks covered both | Trim and validate before API request | — | Pass |
| FR-04, FR-10 | AC-21 | Open details with empty recommendations | Automated no-related state with usable details | Related section degrades independently | — | Pass |
| FR-10 | AC-23 | Select one of two same-title matches | Automated selected-ID assertions; earlier live Batman variants | Card links use the selected ID | — | Pass |
| FR-11, FR-03 | AC-24 | Spin and compare the centered poster, summary and link | Automated eligible-candidate selection; INC-05 Chrome verified center and matching ID | Bounded Discover sample, centered result | — | Pass |
| FR-11 | AC-25 | Select Spin Again | Automated exclusion and INC-05 Chrome verified a different result in place | Browser sends previous TMDb ID | — | Pass |
| FR-11, FR-04 | AC-26 | Spin with an empty candidate fixture | Automated no-eligible-movies response; browser retry flow covered under INC-05 | Inline retry, existing page remains usable | — | Pass |
| FR-01, FR-11 | AC-27 | Open spin endpoint signed out | Automated login redirect; earlier Chrome checked direct access | Protected endpoint | — | Pass |
| FR-12 | AC-28 | Open poster cards and exercise an image failure | Automated markup/fallback checks; Chrome rerun verified broken-image placeholder and live poster | Shared poster templates and image error handling | — | Pass |
| FR-16 | AC-33 | Select Comedy | Automated fixture displays both matching titles without rating/runtime restrictions; live Chrome selection | TMDb genre validation | — | Pass |
| FR-16 | AC-34 | Select Comedy and Family | Automated ALL fixture; 20 live rendered results matched the response and both genre IDs | Comma-separated TMDb genre IDs and server filtering | — | Pass |
| FR-16, FR-04 | AC-35 | Clear the genres and request an invalid ID | Automated popular fallback and rejection before Discover; earlier Chrome Clear All | Validate IDs against the cached genre catalog | — | Pass |
| FR-10 | AC-36 | Search, select a result and open a related movie | Automated selectable search matches and API-supplied related results; live Chrome rendered Batman’s recommendations | TMDb movie recommendations | — | Pass |
| FR-06 | AC-37 | Save twice and reopen after signing back in | Automated uniqueness and persistence; Chrome rerun and independent Django process read the SQLite save | Unique constraint on user and movie | — | Pass |
| FR-06, FR-01 | AC-38 | Open a second account and attempt cross-account removal | Automated ownership denial; Chrome new account empty while another has a save | Filter by authenticated owner | — | Pass |
| FR-06 | AC-39 | Remove an owned save | Automated CSRF, POST-only, and ownership checks; Chrome toggled to Save in place | Owner-scoped POST | — | Pass |
| FR-04 | AC-40 | Simulate a TMDb failure | Automated error responses, hidden token and retained watchlist title; earlier browser roulette retry | Service error handling and local title snapshot | — | Pass |
| FR-03, FR-04 | AC-41 | Open an unknown movie or missing-field fixture | Automated missing-movie, description and rating messages | Display explicit unavailable states | — | Pass |
| FR-17 | AC-42 | Open Home signed out and follow account links | Automated link and protected access checks; Chrome opened registration and login | Public welcome; protected discovery | — | Pass |
| FR-09, FR-10, FR-16 | AC-43 | Show popular cards, Batman search/details/related, and Comedy + Family | Live Chrome rendered all required data and the attribution notice and logo. Connectivity returned HTTP 200 for 19 genres and 20 popular movies. | Server-only TMDb token; official attribution | — | Pass |
