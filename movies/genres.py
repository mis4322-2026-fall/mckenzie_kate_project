"""Backend workflow for selecting and discovering movies by TMDb genre."""

from django import forms
from django.core.cache import cache
from django.core.exceptions import ValidationError

from . import tmdb


GENRE_CACHE_TIMEOUT = 24 * 60 * 60
GENRE_UNAVAILABLE = "Movie genres are temporarily unavailable. Please try again later."


def get_genre_choices(*, language="en-US"):
    """Return official genre records, refreshing the cache on demand."""
    key = f"tmdb:movie-genres:{language}"
    genres = cache.get(key)
    if genres is not None:
        return genres

    try:
        genres = tmdb.get_movie_genres(language=language)
    except tmdb.TMDbError as error:
        raise tmdb.TMDbError(GENRE_UNAVAILABLE) from error
    if not genres:
        raise tmdb.TMDbError(GENRE_UNAVAILABLE)

    cache.set(key, genres, timeout=GENRE_CACHE_TIMEOUT)
    return genres


def validate_genre_ids(submitted_ids, *, language="en-US"):
    """Validate repeated genre values (for example, request.GET.getlist("genre"))."""
    if not submitted_ids:
        raise ValidationError("Select at least one movie genre.", code="required")

    field = forms.TypedMultipleChoiceField(
        choices=[(genre["id"], genre["name"]) for genre in get_genre_choices(language=language)],
        coerce=int,
        error_messages={"invalid_choice": "Select only valid movie genres."},
    )
    return list(dict.fromkeys(field.clean(submitted_ids)))


def discover_by_genres(submitted_ids, *, language="en-US", page=1):
    """Return movies from one TMDb page that contain every selected genre."""
    movies, _ = discover_genre_page(submitted_ids, language=language, page=page)
    return movies


def discover_genre_page(submitted_ids, *, language="en-US", page=1):
    """Validate a selection and return the matching movies and pagination flag."""
    genre_ids = validate_genre_ids(submitted_ids, language=language)
    try:
        return tmdb.discover_movies_page(genre_ids, language=language, page=page)
    except tmdb.TMDbError as error:
        raise tmdb.TMDbError("Movie results are temporarily unavailable. Please try again later.") from error
