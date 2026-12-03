import random
import re
from datetime import date
from urllib.parse import urlencode

from django import forms
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.shortcuts import render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from . import tmdb
from .genres import discover_genre_page, get_genre_choices


class MovieSearchForm(forms.Form):
    q = forms.CharField(max_length=200, error_messages={"required": "Enter a movie title."})
    page = forms.IntegerField(required=False, min_value=1, max_value=tmdb.DISCOVER_PAGE_LIMIT)


@require_safe
def welcome(request):
    context = {}
    try:
        movies, _ = tmdb.get_popular_page()
        popular = [movie_display(movie) for movie in movies]
        context["movies"] = popular[:6]
        today = timezone.localdate()
        preview = [movie_display(movie) for movie in movies if roulette_eligible(movie, today)][:5]
        if preview and len(preview) % 2 == 0:
            preview.pop()
        context["roulette_preview"] = preview
        context["roulette_center"] = len(preview) // 2
        context["featured"] = next((movie for movie in popular if movie["backdrop_url"]), None)
    except tmdb.TMDbError:
        context["popular_error"] = "Popular movies are temporarily unavailable."
    try:
        context["genres"] = get_genre_choices()
    except tmdb.TMDbError as error:
        context["genre_error"] = str(error)
    return render(request, "welcome.html", context)


@login_required
def dashboard(request):
    return welcome(request)


@never_cache
@login_required
@require_safe
def roulette_spin(request):
    try:
        previous = forms.IntegerField(min_value=1, required=False).clean(request.GET.get("previous"))
    except ValidationError:
        return JsonResponse({"error": "Start a new spin by refreshing Home."}, status=400)

    try:
        genre_names = {genre["id"]: genre["name"] for genre in get_genre_choices()}
        today = timezone.localdate()
        candidates = {}
        # Sample two distinct genres and two distinct pages from the first five.
        genres = random.sample(list(genre_names), k=min(2, len(genre_names)))
        for genre, page in zip(genres, random.sample(range(1, 6), k=len(genres))):
            for movie in tmdb.get_roulette_page(genre, page, today):
                if movie["id"] != previous and roulette_eligible(movie, today):
                    candidates.setdefault(movie["id"], movie)
    except tmdb.TMDbError:
        return JsonResponse({"error": "Movie Roulette is temporarily unavailable. Please try again."}, status=503)

    if not candidates:
        return JsonResponse({"error": "No eligible movies turned up. Give it another spin."}, status=404)

    movie = random.choice(list(candidates.values()))
    selected = movie_display(movie)
    overview = movie.get("overview")
    selected.update(
        genres=[genre_names[genre] for genre in movie["genre_ids"] if genre in genre_names],
        description=overview.strip() if isinstance(overview, str) else "",
        details_url=reverse("movie_detail", args=[movie["id"]]),
    )
    others = [candidate for candidate in candidates.values() if candidate["id"] != movie["id"]]
    reel = [
        movie_display(candidate)
        for candidate in random.sample(others, k=min(10, len(others)))
    ]
    return JsonResponse({"movie": selected, "posters": reel})


def roulette_eligible(movie, today):
    release_date = movie.get("release_date")
    if movie.get("adult") is not False or not isinstance(release_date, str):
        return False
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", release_date):
        return False
    try:
        return date.fromisoformat(release_date) <= today
    except ValueError:
        return False


@login_required
@require_safe
def browse(request):
    submitted = request.GET.getlist("genre")
    context = {"filtered": bool(submitted)}
    status = 200
    try:
        context["genres"] = [
            {**genre, "selected": str(genre["id"]) in submitted}
            for genre in get_genre_choices()
        ]
    except tmdb.TMDbError as error:
        context["genre_error"] = str(error)
        status = 503
        if submitted:
            return render(request, "movies/browse.html", context, status=status)

    try:
        page = forms.IntegerField(min_value=1, max_value=tmdb.DISCOVER_PAGE_LIMIT).clean(
            request.GET.get("page", "1")
        )
        if submitted:
            movies, has_more = discover_genre_page(submitted, page=page)
        else:
            movies, has_more = tmdb.get_popular_page(page=page)
        query = {"genre": list(dict.fromkeys(submitted))}
        context["movies"] = [movie_display(movie) for movie in movies]
        context["selection"] = urlencode(query, doseq=True)
        if has_more:
            context["next_query"] = urlencode({**query, "page": page + 1}, doseq=True)
    except ValidationError as error:
        context["error"] = error.messages[0]
        status = 400
    except tmdb.TMDbError:
        context["error"] = "Movie results are temporarily unavailable. Please try again later."
        status = 503
    return render(request, "movies/browse.html", context, status=status)


@login_required
@require_safe
def movie_search(request):
    form = MovieSearchForm(request.GET)
    context = {"search_title": request.GET.get("q", "")[:200]}
    status = 200
    if not form.is_valid():
        context["error"] = next(iter(form.errors.values()))[0]
        status = 400
    else:
        query = form.cleaned_data["q"]
        page = form.cleaned_data["page"] or 1
        context.update(search_title=query, page=page, selection=urlencode({"q": query, "page": page}))
        try:
            movies, has_more = tmdb.search_movies(query, page=page)
            context["movies"] = [movie_display(movie) for movie in movies]
            if has_more:
                context["next_query"] = urlencode({"q": query, "page": page + 1})
        except tmdb.TMDbError:
            context["error"] = "Movie search is temporarily unavailable. Please try again."
            status = 503
        if page > 1:
            context["previous_query"] = urlencode({"q": query, "page": page - 1})
    return render(request, "movies/search.html", context, status=status)


@login_required
@require_safe
def movie_detail(request, tmdb_id):
    selection = urlencode({"genre": request.GET.getlist("genre")}, doseq=True)
    context = {"selection": selection}
    search = MovieSearchForm(request.GET)
    if "q" in request.GET and search.is_valid():
        query = search.cleaned_data["q"]
        context.update(
            search_title=query,
            search_selection=urlencode({"q": query, "page": search.cleaned_data["page"] or 1}),
        )
    status = 200
    try:
        if tmdb_id == 0:
            raise tmdb.TMDbNotFound()
        movie = tmdb.get_movie_details(tmdb_id)
        context["movie"] = movie_display(movie)
        context["genres"] = [genre["name"] for genre in movie["genres"]]
        overview = movie.get("overview")
        context["description"] = overview.strip() if isinstance(overview, str) else ""
    except tmdb.TMDbNotFound:
        context["error"] = "This movie could not be found."
        status = 404
    except tmdb.TMDbError:
        context["error"] = "Movie details are temporarily unavailable. Please try again later."
        status = 503
    else:
        try:
            recommended = tmdb.get_movie_recommendations(tmdb_id)
            context["recommendations"] = [movie_display(movie) for movie in recommended]
        except tmdb.TMDbError:
            context["recommendation_error"] = "Related movies are temporarily unavailable. Try again later."
    return render(request, "movies/detail.html", context, status=status)


def tmdb_image_url(path, size):
    if isinstance(path, str) and re.fullmatch(r"/[A-Za-z0-9_-]+\.(jpg|png|webp)", path):
        return f"https://image.tmdb.org/t/p/{size}{path}"
    return ""


def movie_display(movie):
    release_date = movie.get("release_date")
    year = release_date[:4] if isinstance(release_date, str) and re.fullmatch(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}", release_date
    ) else ""
    rating = movie.get("vote_average")
    votes = movie.get("vote_count")
    rated = type(rating) in (int, float) and 0 <= rating <= 10 and votes != 0
    return {
        "id": movie["id"],
        "title": movie["title"],
        "poster_url": tmdb_image_url(movie.get("poster_path"), "w500"),
        "backdrop_url": tmdb_image_url(movie.get("backdrop_path"), "w1280"),
        "year": year,
        "rating": f"{rating:.1f}" if rated else "",
    }
