import json
from unittest.mock import call, patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from . import tmdb
from .test_genres import GENRES


COMEDY = {
    "id": 1, "title": "Moonlight Picnic", "genre_ids": [35],
    "poster_path": "/picnic.jpg", "release_date": "2024-01-02",
    "vote_average": 7.63, "vote_count": 10,
}
FAMILY_COMEDY = {"id": 2, "title": "Garden of Laughs", "genre_ids": [35, 10751]}
DETAILS = {**COMEDY, "genres": [GENRES[0]], "overview": "A group plans a picnic."}


def discovery_page(*movies, page=1, total_pages=1):
    return {"page": page, "total_pages": total_pages, "results": list(movies)}


@override_settings(CACHES={
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "browse-tests",
    },
})
class BrowseTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user("movie_viewer")

    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.browse = reverse("browse")
        self.detail = reverse("movie_detail", args=[1])

    def sign_in(self):
        self.client.force_login(self.user)

    @patch("movies.tmdb._get_payload")
    def test_anonymous_access_redirects_before_contacting_tmdb(self, fetch):
        for url in (self.browse, self.detail):
            self.assertRedirects(self.client.get(url), f"/accounts/login/?next={url}")
        fetch.assert_not_called()

    @patch("movies.tmdb._get_payload")
    def test_home_dashboard_and_browse_navigation(self, fetch):
        self.sign_in()
        featured = {**COMEDY, "backdrop_path": "/backdrop.jpg"}
        fetch.side_effect = [
            discovery_page(featured, featured, total_pages=2),
            {"genres": GENRES},
            discovery_page(FAMILY_COMEDY, page=2, total_pages=2),
        ]
        for page in ("welcome", "dashboard"):
            response = self.client.get(reverse(page))
            self.assertContains(response, f'href="{self.browse}"')
            self.assertContains(response, "https://image.tmdb.org/t/p/w1280/backdrop.jpg")
            self.assertContains(response, "data-movie-id=", count=1)
            self.assertContains(response, f'href="{self.detail}"')
            self.assertContains(response, "2024")
            self.assertContains(response, "TMDb 7.6/10")
            self.assertContains(response, f'href="{self.browse}?genre=35"')
        response = self.client.get(self.browse)
        self.assertContains(response, 'href="/"')
        self.assertContains(response, "Popular Movies")
        self.assertContains(response, "Moonlight Picnic")
        self.assertContains(response, "Comedy")
        self.assertContains(response, "Family")
        self.assertContains(response, "Clear All")
        self.assertContains(response, "This product uses the TMDB API")
        self.assertNotContains(response, " checked")
        self.assertNotContains(response, "Find Movies")
        self.assertContains(response, "?page=2#results-heading")

        response = self.client.get(self.browse, {"page": 2})
        self.assertContains(response, "Garden of Laughs")
        self.assertNotContains(response, "Load More")
        self.assertEqual(fetch.call_count, 3)
        fetch.assert_called_with("/3/movie/popular", language="en-US", page=2)

    @patch("movies.tmdb._get_payload")
    def test_single_genre_displays_cards_and_preserves_selection(self, fetch):
        self.sign_in()
        fetch.side_effect = [{"genres": GENRES}, discovery_page(COMEDY, FAMILY_COMEDY)]
        response = self.client.get(self.browse, {"genre": 35})
        self.assertContains(response, 'value="35" checked')
        self.assertContains(response, "Moonlight Picnic")
        self.assertContains(response, "Garden of Laughs")
        self.assertContains(response, "https://image.tmdb.org/t/p/w500/picnic.jpg")
        self.assertContains(response, "2024")
        self.assertContains(response, "TMDb 7.6/10")
        self.assertContains(response, f'href="{self.detail}?genre=35"')
        self.assertNotContains(response, "Load More")

    @patch("movies.tmdb._get_payload")
    def test_multiple_genres_pagination_and_deduplication_within_page(self, fetch):
        self.sign_in()
        second_movie = {**FAMILY_COMEDY, "id": 3, "title": "Sunday Matinee"}
        fetch.side_effect = [
            {"genres": GENRES},
            discovery_page(COMEDY, FAMILY_COMEDY, FAMILY_COMEDY, total_pages=2),
            discovery_page(FAMILY_COMEDY, second_movie, page=2, total_pages=2),
        ]
        response = self.client.get(self.browse, {"genre": [35, 10751]})
        self.assertContains(response, "Garden of Laughs", count=1)
        self.assertNotContains(response, "Moonlight Picnic")
        self.assertContains(response, 'value="10751" checked')
        self.assertContains(response, "?genre=35&amp;genre=10751&amp;page=2#results-heading")
        fetch.assert_called_with(
            "/3/discover/movie", with_genres="35,10751", language="en-US", page=1,
        )

        response = self.client.get(self.browse, {"genre": [35, 10751], "page": 2})
        self.assertContains(response, "Sunday Matinee")
        self.assertContains(response, 'value="10751" checked')
        self.assertNotContains(response, "Load More")
        fetch.assert_called_with(
            "/3/discover/movie", with_genres="35,10751", language="en-US", page=2,
        )

    @patch("movies.tmdb._get_payload")
    def test_initial_page_displays_up_to_twenty_and_respects_provider_page_limit(self, fetch):
        self.sign_in()
        movies = [{**COMEDY, "id": number} for number in range(1, 21)]
        fetch.side_effect = [
            {"genres": GENRES},
            discovery_page(*movies, total_pages=999),
            discovery_page(COMEDY, page=500, total_pages=999),
        ]
        self.assertContains(self.client.get(self.browse, {"genre": 35}), "data-movie-id=", count=20)
        self.assertNotContains(self.client.get(self.browse, {"genre": 35, "page": 500}), "Load More")

    @patch("movies.tmdb._get_payload", return_value={"genres": GENRES})
    def test_selection_and_page_errors_prevent_discovery(self, fetch):
        self.sign_in()
        for query, message in (
            ({"genre": [35, 99999]}, "Select only valid movie genres."),
            ({"page": 501}, "less than or equal to 500"),
        ):
            with self.subTest(query=query):
                self.assertContains(self.client.get(self.browse, query), message, status_code=400)
        fetch.assert_called_once_with("/3/genre/movie/list", language="en-US")

    @patch("movies.tmdb._get_payload")
    def test_empty_results_and_service_failures_are_distinct(self, fetch):
        self.sign_in()
        fetch.side_effect = [
            tmdb.TMDbError("timeout"),
            discovery_page(COMEDY),
            {"genres": GENRES},
            discovery_page(total_pages=0),
            tmdb.TMDbError("timeout"),
        ]
        self.assertContains(self.client.get(self.browse), "Movie genres are temporarily unavailable", status_code=503)
        query = {"genre": 35}
        self.assertContains(self.client.get(self.browse, query), "No matching movies")
        failed = self.client.get(self.browse, query)
        self.assertContains(failed, "Movie results are temporarily unavailable", status_code=503)
        self.assertNotContains(failed, "No matching movies", status_code=503)
        self.assertContains(failed, 'value="35" checked', status_code=503)

    @patch.dict("os.environ", {"TMDB_READ_ACCESS_TOKEN": "private-test-value"})
    @patch("movies.tmdb.http.client.HTTPSConnection")
    def test_details_render_and_keep_bearer_token_server_side(self, connect):
        self.sign_in()
        connection = connect.return_value
        upstream = connection.getresponse.return_value
        upstream.status = 200
        upstream.read.side_effect = [json.dumps(data).encode() for data in (DETAILS, {"results": []})]
        response = self.client.get(self.detail, {"genre": 35})
        for value in ("Moonlight Picnic", "Comedy", "A group plans a picnic.",
                      "TMDb 7.6/10", "/picnic.jpg", f"{self.browse}?genre=35"):
            self.assertContains(response, value)
        self.assertNotContains(response, "private-test-value")
        headers = {"Authorization": "Bearer private-test-value", "Accept": "application/json"}
        self.assertEqual(connection.request.call_args_list, [
            call("GET", "/3/movie/1?language=en-US", headers=headers),
            call("GET", "/3/movie/1/recommendations?language=en-US", headers=headers),
        ])

    @patch("movies.tmdb._get_payload")
    def test_details_handle_missing_fields_missing_movie_and_service_error(self, fetch):
        self.sign_in()
        fetch.side_effect = [
            {**DETAILS, "poster_path": None, "overview": None, "vote_average": 0, "vote_count": 0},
            {"results": []},
            tmdb.TMDbNotFound(),
            {"id": 1, "title": "Malformed detail"},
        ]
        response = self.client.get(self.detail)
        for fallback in ("Poster unavailable", "No description is available", "Rating unavailable"):
            self.assertContains(response, fallback)
        self.assertNotContains(response, "image.tmdb.org")
        self.assertContains(self.client.get(self.detail), "could not be found", status_code=404)
        self.assertContains(self.client.get(self.detail), "Movie details are temporarily unavailable", status_code=503)
