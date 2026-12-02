"""Server-side access to TMDb movie data."""

import http.client
import json
import os
import ssl
from urllib.parse import urlencode

import truststore


TIMEOUT_SECONDS = 10


class TMDbError(Exception):
    """A configuration, connection, or response error safe to display."""


def _get_records(path, collection, label_field, **params):
    token = os.environ.get("TMDB_READ_ACCESS_TOKEN", "").strip()
    if not token:
        raise TMDbError("Set TMDB_READ_ACCESS_TOKEN before requesting movie data.")
    if not token.isascii() or any(not 33 <= ord(char) <= 126 for char in token):
        raise TMDbError("TMDB_READ_ACCESS_TOKEN contains invalid characters.")

    connection = http.client.HTTPSConnection(
        "api.themoviedb.org",
        timeout=TIMEOUT_SECONDS,
        context=truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT),
    )
    try:
        connection.request(
            "GET",
            f"{path}?{urlencode(params)}",
            headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
        )
        response = connection.getresponse()
        status = response.status
        if status in (401, 403):
            raise TMDbError(f"TMDb denied access (HTTP {status}). Check the read access token.")
        if status == 429:
            raise TMDbError("TMDb rate limit reached (HTTP 429). Try again later.")
        if status != 200:
            raise TMDbError(f"TMDb returned HTTP {status}. Try again later.")
        payload = json.loads(response.read())
    except TimeoutError:
        raise TMDbError("TMDb request timed out. Try again later.") from None
    except (OSError, http.client.HTTPException):
        raise TMDbError("Could not connect to TMDb. Try again later.") from None
    except (ValueError, RecursionError):
        raise TMDbError("TMDb returned invalid JSON. Try again later.") from None
    finally:
        connection.close()

    records = payload.get(collection) if isinstance(payload, dict) else None
    if not isinstance(records, list):
        raise TMDbError(f"TMDb response is missing the {collection} list.")
    for record in records:
        if not _has_identity(record, label_field):
            raise TMDbError(f"TMDb returned an invalid entry in {collection}.")
    return records


def _has_identity(record, label_field):
    if not isinstance(record, dict):
        return False
    identifier = record.get("id")
    label = record.get(label_field)
    return (
        type(identifier) is int and identifier > 0
        and isinstance(label, str) and bool(label.strip())
    )


def get_movie_genres(*, language="en-US"):
    """Return TMDb genre records with IDs and names."""
    return _get_records("/3/genre/movie/list", "genres", "name", language=language)


def get_popular_movies(*, language="en-US", page=1):
    """Return one page of TMDb popular movie records in provider order."""
    return _get_records("/3/movie/popular", "results", "title", language=language, page=page)


def discover_movies_with_genres(genre_ids, *, language="en-US", page=1):
    """Request one page using TMDb's comma-separated AND filter."""
    movies = _get_records(
        "/3/discover/movie",
        "results",
        "title",
        with_genres=",".join(map(str, genre_ids)),
        language=language,
        page=page,
    )
    selected = set(genre_ids)
    matches = []
    for movie in movies:
        movie_genres = movie.get("genre_ids")
        if not isinstance(movie_genres, list) or any(type(value) is not int for value in movie_genres):
            raise TMDbError("TMDb returned invalid movie genre IDs.")
        if selected.issubset(movie_genres):
            matches.append(movie)
    return matches
