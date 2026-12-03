# Movie Finder

Movie Finder shows popular movies and the TMDb genre catalog on Home. Sign in to search by title, browse by genre, spin Movie Roulette, or open movie details and related recommendations. Accounts and sessions use SQLite, and logout uses a CSRF-protected POST.

Use **Create Account** on Home or the login page. Choose a unique username and confirm a password that meets the form’s requirements. Successful registration signs you in, opens the dashboard, and gives you an empty private watchlist.

## macOS / Linux

Use Python 3.14 (the build used 3.14.3). From the project directory:

```sh
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py runserver
```

## Windows PowerShell

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py runserver
```

The optional `manage.py create_demo_user` command creates an ordinary user and prompts for a password twice without displaying it. Choose a fictional username and a unique password; no credentials ship with the project. Optional admin access can be created with `manage.py createsuperuser` using the same interpreter.

Open http://127.0.0.1:8000/. With TMDb configured, Home displays a rotating movie backdrop, up to six popular movie cards, and genre links. The backdrop pauses on hover or keyboard focus within the hero and stays still when the system requests reduced motion. Use Tab to reveal **Skip to content**, then press Enter to focus the main content. Open a movie card or a genre link and sign in when prompted. On **Browse by Genre**, select Comedy, add Family, and watch the results update automatically. **Load More** appends the next page. **Clear All** restores page one of popular movies. Genre changes require JavaScript. Log out and revisit http://127.0.0.1:8000/movies/browse/ to see the login restriction. Stop the server with Ctrl+C. SQLite data remains in ignored `db.sqlite3`.

## Title search and related movies

Sign in and use **Search movies** in the header on Home, Browse by Genre, search results, or movie details. Enter a full or partial title such as **Batman**. The results show posters, titles, release years, and TMDb ratings when available. Use the release year to distinguish identical titles and **Next** or **Previous** to move through results while keeping your search.

Choose a result and scroll below its details to **You Might Also Like**. Each card opens that movie’s details, and **Search Results** returns to your original query and page. TMDb supplies the first page of recommendations for the selected movie. Movie Finder removes repeat IDs and the selected movie. The details remain readable if related movies are unavailable. Search and recommendations work with standard page navigation.

## Movie Roulette

On Home, find **Movie Roulette** between **Popular Movies** and **Explore by Genre**. Sign in and choose **Spin the Wheel**. The poster row slows to a stop in about 2.5 seconds, and the centered movie's year, TMDb rating out of 10, genres, and description appear below. **Spin Again** excludes the last result in that page visit, and **View Movie Details** opens the movie's existing details page. Roulette needs JavaScript. With reduced motion enabled, the poster changes immediately after the response arrives.

Django samples two distinct TMDb genres and two distinct page numbers from 1–5 per spin. It filters out adult movies and movies with future or invalid release dates, removes duplicate IDs, and chooses from the resulting pool. The preview uses released, non-adult movies from the homepage's popular response. If TMDb returns no eligible movies or a request fails, the section shows a retry message. Movies with missing or failed poster images use placeholders.

## My Watchlist

Run the setup migration before starting the app. Sign in, open a movie, and select **Save** beside the rating. The bookmark changes to **Saved** in place. Select it again to remove the movie. **My Watchlist** in the header shows your saved movies and count. Open a movie by selecting its card, or select **Remove** below the card and confirm.

Each save belongs to your account and persists in SQLite after logout and restart. If TMDb cannot supply current details, the saved title and Remove action remain available. Poster, year, and rating use placeholders when unavailable. New saves require TMDb to verify the movie. The list requests current metadata for each saved movie, so a long list can take longer to load. With JavaScript disabled, the details bookmark submits a regular form and reloads the page.

## Configuration

These are local development settings (`DEBUG=True`, localhost only). The TMDb token is required for movie data. Authentication works without it. Settings read `DJANGO_SECRET_KEY` from the process environment. If absent, a temporary random key is generated each process, so existing sessions may require login again after restarting. For stable sessions, set a private random key before running commands:

```sh
export DJANGO_SECRET_KEY='your-private-random-value'
```

PowerShell equivalent:

```powershell
$env:DJANGO_SECRET_KEY = 'your-private-random-value'
```

Use a long randomly generated value; do not commit it. Django automatically loads the project-root `.env` file. Environment variables already set in the process take precedence. SQLite, the virtual environment, and credentials are excluded from Git.

## TMDb connectivity checkpoint

Install the pinned dependencies from `requirements.txt` using the setup commands above. `python-dotenv` loads the project-root `.env` file, and `truststore` uses the operating system's certificate store to verify the TMDb HTTPS connection.

1. Sign in to TMDb and open [account API settings](https://www.themoviedb.org/settings/api). Request developer access for Movie Finder, describe the course project, and review the terms. Copy the **API Read Access Token** from the API settings. [TMDb authentication guide](https://developer.themoviedb.org/docs/authentication-application)
2. Store the token as `TMDB_READ_ACCESS_TOKEN` in the project-root `.env` file. Use the token itself without a `Bearer` prefix. Git ignores this file. Run the connectivity check from the project directory.

   ```sh
   .venv/bin/python manage.py check_tmdb
   ```

   On Windows, use `.\.venv\Scripts\python.exe manage.py check_tmdb`.
3. A passing check prints HTTP 200 for both endpoints, each with a positive count and a sample ID and name or title. Copy those results into the build log. A missing credential, request failure, malformed response or empty collection makes the command exit with an error.

## Checks

```sh
.venv/bin/python manage.py check
.venv/bin/python manage.py makemigrations --check --dry-run
.venv/bin/python manage.py migrate --check
.venv/bin/python manage.py test
```

On Windows, substitute `.\.venv\Scripts\python.exe` for the interpreter. Tests create temporary accounts with random passwords in a separate test database.

See the [build log](deliverables/04-build-log.md) for live TMDb results and accessibility limitations and the [final audit and video outline](deliverables/05-delivery.md) for coverage of all proposal criteria.
