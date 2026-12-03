from unittest.mock import call, patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from . import tmdb
from .test_browse import COMEDY, DETAILS, FAMILY_COMEDY, discovery_page


@patch("movies.tmdb._get_payload")
class MovieSearchTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user("search_viewer")
        cls.search = reverse("movie_search")
        cls.detail = reverse("movie_detail", args=[1])

    def setUp(self):
        self.client.force_login(self.user)

    def test_full_and_partial_titles_use_tmdb_search(self, fetch):
        fetch.return_value = discovery_page(COMEDY)
        for entered, query in (("  Moonlight Picnic  ", "Moonlight Picnic"), ("Moonlight", "Moonlight")):
            with self.subTest(query=query):
                response = self.client.get(self.search, {"q": entered})
                self.assertContains(response, "Moonlight Picnic")
                self.assertContains(response, "2024")
                self.assertContains(response, "TMDb 7.6/10")
                self.assertContains(response, 'alt="Poster for Moonlight Picnic"')
                fetch.assert_called_with(
                    "/3/search/movie", query=query, include_adult="false", language="en-US", page=1,
                )

    def test_blank_unknown_and_invalid_input(self, fetch):
        for params in ({}, {"q": "   "}):
            self.assertContains(self.client.get(self.search, params), "Enter a movie title.", status_code=400)
        for params in ({"q": "a" * 201}, {"q": "Moonlight", "page": "501"}):
            self.assertEqual(self.client.get(self.search, params).status_code, 400)
        fetch.assert_not_called()
        fetch.return_value = discovery_page(total_pages=0)
        self.assertContains(self.client.get(self.search, {"q": "Unknown"}), "No movies matched")

    def test_identical_titles_open_details_and_recommendations_by_selected_id(self, fetch):
        remake = {**COMEDY, "id": 3, "release_date": "1999-02-01"}
        fetch.side_effect = [
            discovery_page(COMEDY, remake),
            {**DETAILS, **remake, "overview": "Remake description"},
            {"results": [remake, FAMILY_COMEDY, FAMILY_COMEDY]},
            {**FAMILY_COMEDY, "genres": []},
            {"results": []},
        ]
        query = "q=Moonlight&page=1"
        response = self.client.get(self.search, {"q": "Moonlight"})
        self.assertContains(response, f'href="{self.detail}?q=Moonlight&amp;page=1"')
        self.assertContains(response, 'href="/movies/3/?q=Moonlight&amp;page=1"')
        self.assertContains(response, "1999")
        self.assertContains(response, "2024")

        detail = self.client.get(f"/movies/3/?{query}")
        self.assertContains(detail, "Remake description")
        self.assertContains(detail, "You Might Also Like")
        self.assertContains(detail, "Garden of Laughs", count=1)
        self.assertNotContains(detail, 'data-movie-id="3"')
        self.assertContains(detail, 'href="/movies/2/?q=Moonlight&amp;page=1"')
        self.assertContains(detail, f'href="{self.search}?q=Moonlight&amp;page=1"')
        related = self.client.get(f"/movies/2/?{query}")
        self.assertContains(related, "<h1>Garden of Laughs</h1>")
        self.assertContains(related, "No related movies are available")
        self.assertEqual(fetch.call_args_list[1:], [
            call("/3/movie/3", language="en-US"),
            call("/3/movie/3/recommendations", language="en-US"),
            call("/3/movie/2", language="en-US"),
            call("/3/movie/2/recommendations", language="en-US"),
        ])

    def test_missing_poster_year_and_rating_render_fallbacks(self, fetch):
        fetch.return_value = discovery_page(FAMILY_COMEDY)
        response = self.client.get(self.search, {"q": "Garden"})
        for text in ("Garden of Laughs", "Poster unavailable", "Year unavailable", "Rating unavailable"):
            self.assertContains(response, text)
        self.assertNotContains(response, "<img src=\"https://image.tmdb.org")

    def test_search_and_recommendation_errors(self, fetch):
        fetch.side_effect = [
            tmdb.TMDbError("sensitive upstream error"),
            {"page": 1, "results": []},
            DETAILS,
            tmdb.TMDbError("sensitive upstream error"),
        ]
        for _ in range(2):
            search = self.client.get(self.search, {"q": "Moonlight"})
            self.assertContains(search, "Movie search is temporarily unavailable", status_code=503)
            self.assertNotContains(search, "sensitive upstream error", status_code=503)
            self.assertContains(search, 'value="Moonlight"', status_code=503)
        detail = self.client.get(self.detail)
        self.assertContains(detail, "A group plans a picnic.")
        self.assertContains(detail, "Related movies are temporarily unavailable")
        self.assertNotContains(detail, "sensitive upstream error")

    def test_anonymous_requests_stop_before_search_or_recommendations(self, fetch):
        self.client.logout()
        self.assertRedirects(
            self.client.get(self.search, {"q": "Moonlight"}),
            f"/accounts/login/?next={self.search}%3Fq%3DMoonlight",
        )
        self.assertRedirects(self.client.get(self.detail), f"/accounts/login/?next={self.detail}")
        fetch.assert_not_called()

    def test_pagination_encodes_and_retains_query_and_stops_at_last_page(self, fetch):
        fetch.side_effect = [
            discovery_page(COMEDY, total_pages=2),
            discovery_page(FAMILY_COMEDY, page=2, total_pages=2),
            discovery_page(COMEDY, page=500, total_pages=700),
        ]
        first = self.client.get(self.search, {"q": "Moon & Stars"})
        self.assertContains(first, 'href="?q=Moon+%26+Stars&amp;page=2"')
        second = self.client.get(f"{self.search}?q=Moon+%26+Stars&page=2")
        self.assertContains(second, "Garden of Laughs")
        self.assertContains(second, 'href="?q=Moon+%26+Stars&amp;page=1"')
        self.assertContains(second, 'href="/movies/2/?q=Moon+%26+Stars&amp;page=2"')
        self.assertNotContains(second, ">Next</a>")
        fetch.assert_called_with(
            "/3/search/movie", query="Moon & Stars", include_adult="false", language="en-US", page=2,
        )
        self.assertNotContains(self.client.get(self.search, {"q": "Moon", "page": 500}), ">Next</a>")
