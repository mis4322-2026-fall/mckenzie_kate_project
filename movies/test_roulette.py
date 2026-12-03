from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from . import tmdb


GENRES = [{"id": 35, "name": "Comedy"}, {"id": 18, "name": "Drama"}]
MOVIE = {
    "id": 1, "title": "Sunday Picnic", "release_date": "2024-01-01",
    "adult": False, "genre_ids": [35, 18], "overview": "Friends plan a picnic.",
    "poster_path": "/picnic.jpg", "vote_average": 7.8, "vote_count": 10,
}
SECOND = {**MOVIE, "id": 2, "title": "Rainy Evening", "genre_ids": [18], "poster_path": None}


class RouletteTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user("roulette_viewer")

    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.spin = reverse("roulette_spin")

    @patch("movies.tmdb._get_payload")
    def test_public_preview_and_authenticated_controls(self, fetch):
        def response(path, **params):
            if path == "/3/movie/popular":
                return {"page": 1, "total_pages": 1, "results": [MOVIE]}
            return {"genres": GENRES}

        fetch.side_effect = response
        home = self.client.get(reverse("welcome"))
        self.assertContains(home, 'data-poster-id="1" data-centered')
        self.assertContains(home, "Log in to spin")
        self.assertNotContains(home, "Spin the Wheel")
        self.assertNotContains(home, "hero-button")
        html = home.content.decode()
        self.assertLess(html.index("Popular Movies"), html.index("Movie Roulette"))
        self.assertLess(html.index("Movie Roulette"), html.index("Explore by Genre"))

        self.client.force_login(self.user)
        self.assertContains(self.client.get(reverse("dashboard")), "Spin the Wheel")
        self.assertEqual(fetch.call_count, 2)

    @patch("movies.tmdb._get_payload")
    def test_spin_requires_login_and_valid_input(self, fetch):
        self.assertRedirects(self.client.get(self.spin), f"/accounts/login/?next={self.spin}")
        self.client.force_login(self.user)
        self.assertEqual(self.client.post(self.spin).status_code, 405)
        self.assertEqual(self.client.get(self.spin, {"previous": "invalid"}).status_code, 400)
        fetch.assert_not_called()

    @patch("movies.views.random.choice", side_effect=lambda candidates: candidates[0])
    @patch("movies.views.random.sample", side_effect=lambda population, k: list(population)[:k])
    @patch("movies.tmdb._get_payload")
    def test_multiple_genres_and_pages_filter_movies_and_exclude_previous(self, fetch, sample, choice):
        fetch.side_effect = [
            {"genres": GENRES},
            {"page": 1, "total_pages": 5, "results": [
                MOVIE,
                {**MOVIE, "id": 3, "adult": True},
                {**MOVIE, "id": 4, "release_date": "9999-01-01"},
                {**MOVIE, "id": 5, "release_date": "2024-02-30"},
                {**MOVIE, "id": 6, "release_date": ""},
            ]},
            {"page": 2, "total_pages": 5, "results": [MOVIE, SECOND]},
        ]
        self.client.force_login(self.user)
        response = self.client.get(self.spin)
        self.assertEqual(response.status_code, 200)
        self.assertIn("no-store", response["Cache-Control"])
        data = response.json()
        self.assertEqual(data["movie"], {
            "id": 1, "title": MOVIE["title"], "poster_url": "https://image.tmdb.org/t/p/w500/picnic.jpg",
            "backdrop_url": "", "year": "2024", "rating": "7.8",
            "genres": ["Comedy", "Drama"], "description": MOVIE["overview"],
            "details_url": reverse("movie_detail", args=[1]),
        })
        self.assertEqual([poster["id"] for poster in data["posters"]], [2])
        self.assertEqual(data["posters"][0]["poster_url"], "")
        date_filter = {"primary_release_date.lte": timezone.localdate().isoformat()}
        for call, genre, page in zip(fetch.call_args_list[1:], ["35", "18"], [1, 2]):
            self.assertEqual(call.args, ("/3/discover/movie",))
            self.assertEqual(call.kwargs, {
                "with_genres": genre, "language": "en-US", "page": page,
                "include_adult": "false", **date_filter,
            })

        repeat = self.client.get(self.spin, {"previous": 1}).json()
        self.assertEqual(repeat["movie"]["id"], 2)
        self.assertEqual(repeat["posters"], [])
        self.assertEqual(fetch.call_count, 3)

    @patch("movies.views.get_genre_choices", return_value=GENRES)
    @patch("movies.tmdb.get_roulette_page")
    def test_empty_candidates_and_service_failure_allow_retry(self, page, genres):
        self.client.force_login(self.user)
        page.return_value = [MOVIE]
        empty = self.client.get(self.spin, {"previous": 1})
        self.assertEqual(empty.status_code, 404)
        self.assertIn("another spin", empty.json()["error"])

        page.side_effect = tmdb.TMDbError("internal details")
        failure = self.client.get(self.spin)
        self.assertEqual(failure.status_code, 503)
        self.assertIn("try again", failure.json()["error"])
        self.assertNotIn("internal details", failure.json()["error"])
