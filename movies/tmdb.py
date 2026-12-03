"""Server-side access to TMDb movie data."""

import http.client
import json
import os
import ssl
from datetime import date
from urllib.parse import urlencode

import truststore
from django.core.cache import cache


TIMEOUT_SECONDS = 10
DISCOVER_PAGE_LIMIT = 500
DISCOVER_PAGE_SIZE = 20


class TMDbError(Exception):
    """A configuration, connection, or response error safe to display."""


class TMDbNotFound(TMDbError):
    """TMDb could not find the requested resource."""


def _get_payload(path, **params):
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
        if status == 404:
            raise TMDbNotFound("TMDb could not find the requested resource.")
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

    if not isinstance(payload, dict):
        raise TMDbError("TMDb returned an invalid response.")
    return payload


def _records(payload, collection, label_field):
    records = payload.get(collection)
    if not isinstance(records, list):
        raise TMDbError(f"TMDb response is missing the {collection} list.")
    for record in records:
        if not _has_identity(record, label_field):
            raise TMDbError(f"TMDb returned an invalid entry in {collection}.")
    return records


def _get_records(path, collection, label_field, **params):
    return _records(_get_payload(path, **params), collection, label_field)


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


def get_popular_page(*, language="en-US", page=1):
    """Return a cached page of popular movies and its pagination flag."""
    key = f"tmdb:popular-page:{language}:{page}"
    cached = cache.get(key)
    if cached is not None:
        return cached

    payload = _get_payload("/3/movie/popular", language=language, page=page)
    movies = _records(payload, "results", "title")
    has_more = _has_next_page(payload, movies, page)
    unique_movies = {}
    for movie in movies:
        unique_movies.setdefault(movie["id"], movie)
    result = (list(unique_movies.values()), has_more)
    cache.set(key, result, timeout=300)
    return result


def _has_next_page(payload, movies, page):
    total_pages = payload.get("total_pages")
    if (type(total_pages) is not int or total_pages < 0
            or payload.get("page") != page or len(movies) > DISCOVER_PAGE_SIZE):
        raise TMDbError("TMDb returned invalid movie pagination.")
    return page < min(total_pages, DISCOVER_PAGE_LIMIT)


def get_movie_details(movie_id, *, language="en-US"):
    """Return the details of a single movie."""
    movie = _get_payload(f"/3/movie/{movie_id}", language=language)
    if not _has_identity(movie, "title") or movie["id"] != movie_id:
        raise TMDbError("TMDb returned invalid movie details.")
    _records(movie, "genres", "name")
    return movie


def search_movies(query, *, page=1, language="en-US"):
    """Return one page of title matches and whether another page is available."""
    payload = _get_payload(
        "/3/search/movie", query=query, include_adult="false", language=language, page=page,
    )
    movies = _records(payload, "results", "title")
    return movies, _has_next_page(payload, movies, page)


def get_movie_recommendations(movie_id, *, language="en-US"):
    """Return distinct related movies from the first page in TMDb order."""
    movies = _get_records(f"/3/movie/{movie_id}/recommendations", "results", "title", language=language)
    related = {}
    for movie in movies:
        if movie["id"] != movie_id:
            related.setdefault(movie["id"], movie)
    return list(related.values())


def discover_movies_with_genres(genre_ids, *, language="en-US", page=1):
    """Return matching movies from one page, using TMDb's comma-separated AND filter."""
    movies, _ = discover_movies_page(genre_ids, language=language, page=page)
    return movies


def discover_movies_page(genre_ids, *, language="en-US", page=1, released_by=None):
    """Return matching movies and whether TMDb has a subsequent page."""
    selected = set(genre_ids)
    release_filters = {}
    if released_by is not None:
        release_filters = {
            "include_adult": "false",
            "primary_release_date.lte": released_by.isoformat(),
        }
    payload = _get_payload(
        "/3/discover/movie",
        with_genres=",".join(map(str, genre_ids)),
        language=language,
        page=page,
        **release_filters,
    )
    movies = _records(payload, "results", "title")
    has_more = _has_next_page(payload, movies, page)

    matches = {}
    for movie in movies:
        movie_genres = movie.get("genre_ids")
        if not isinstance(movie_genres, list) or any(type(value) is not int for value in movie_genres):
            raise TMDbError("TMDb returned invalid movie genre IDs.")
        if selected.issubset(movie_genres):
            matches.setdefault(movie["id"], movie)
    return list(matches.values()), has_more


def get_roulette_page(genre_id, page, released_by: date):
    key = f"tmdb:roulette:{released_by}:{genre_id}:{page}"
    cached = cache.get(key)
    if cached is None:
        cached, _ = discover_movies_page([genre_id], page=page, released_by=released_by)
        cache.set(key, cached, timeout=300)
    return cached
