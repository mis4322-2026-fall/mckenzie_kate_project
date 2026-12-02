# Movie Finder

Movie Finder shows popular movies and the TMDb genre catalog on Home. Sign in to browse movies by genre or open movie details. Accounts and sessions use SQLite, and logout uses a CSRF-protected POST.

## macOS / Linux

Use Python 3.14 (the build used 3.14.3). From the project directory:

```sh
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py create_demo_user
.venv/bin/python manage.py runserver
```

## Windows PowerShell

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py create_demo_user
.\.venv\Scripts\python.exe manage.py runserver
```

The account command creates an ordinary user and prompts for a password twice without displaying it. Choose a fictional username and a unique password; no credentials ship with the project. Optional admin access can be created with `manage.py createsuperuser` using the same interpreter.

Open http://127.0.0.1:8000/. With TMDb configured, Home displays a movie backdrop, six popular movie cards, and genre links. Open a movie card or a genre link and sign in when prompted. On **Browse by Genre**, select Comedy, add Family, and watch the results update automatically. **Load More** appends the next page. **Clear All** restores page one of popular movies. Genre changes require JavaScript. Log out and revisit http://127.0.0.1:8000/movies/browse/ to see the login restriction. Stop the server with Ctrl+C. SQLite data remains in ignored `db.sqlite3`.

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
.venv/bin/python manage.py test
```

On Windows, substitute `.\.venv\Scripts\python.exe` for the interpreter. Tests create temporary accounts with random passwords in a separate test database.

See [bootstrap evidence](deliverables/03-bootstrap.md) and [build log](deliverables/04-build-log.md) for results and pending screenshots.
