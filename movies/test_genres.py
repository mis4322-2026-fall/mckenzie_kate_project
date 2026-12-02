import json
from unittest.mock import patch

from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.http import QueryDict
from django.test import SimpleTestCase, override_settings

from .genres import discover_by_genres, get_genre_choices, validate_genre_ids
from .tmdb import TMDbError


GENRES = [{"id": 35, "name": "Comedy"}, {"id": 10751, "name": "Family"}]


@override_settings(CACHES={
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "movie-genre-tests",
    },
})
class GenreTests(SimpleTestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    @patch("movies.tmdb.get_movie_genres", return_value=GENRES)
    def test_single_and_multiple_selections_use_official_ids(self, fetch):
        self.assertEqual(validate_genre_ids(["35"]), [35])
        submitted = QueryDict("genre=35&genre=10751&genre=35")
        self.assertEqual(validate_genre_ids(submitted.getlist("genre")), [35, 10751])
        fetch.assert_called_once_with(language="en-US")

    @patch("movies.tmdb._get_payload")
    def test_missing_selection_requires_a_genre_without_api_call(self, request):
        with self.assertRaisesMessage(ValidationError, "Select at least one movie genre."):
            discover_by_genres([])
        request.assert_not_called()

    @patch("movies.tmdb._get_payload", return_value={"genres": GENRES})
    def test_invalid_selection_blocks_discovery(self, request):
        for invalid_id in ("999999", "-35", "", "Comedy", "35|10751", "35,10751"):
            with self.subTest(invalid_id=invalid_id):
                with self.assertRaisesMessage(ValidationError, "Select only valid movie genres."):
                    discover_by_genres(["35", invalid_id])
        request.assert_called_once_with("/3/genre/movie/list", language="en-US")

    @patch("movies.tmdb._get_payload")
    def test_discovery_requires_all_selected_genres(self, request):
        comedy = {"id": 1, "title": "Moonlight Picnic", "genre_ids": [35]}
        both = {"id": 2, "title": "Garden of Laughs", "genre_ids": [35, 10751]}
        family = {"id": 3, "title": "Family Trip", "genre_ids": [10751]}
        request.side_effect = [
            {"genres": GENRES},
            {"results": [comedy, both, family], "page": 1, "total_pages": 1},
        ]

        self.assertEqual(discover_by_genres(["35", "10751"]), [both])
        request.assert_called_with(
            "/3/discover/movie", with_genres="35,10751",
            language="en-US", page=1,
        )

    @patch("movies.tmdb.get_movie_genres", return_value=GENRES)
    def test_cache_reuses_records_and_keeps_languages_separate(self, fetch):
        self.assertEqual(get_genre_choices(), GENRES)
        self.assertEqual(get_genre_choices(), GENRES)
        fetch.assert_called_once_with(language="en-US")

        french = [{"id": 35, "name": "Comédie"}]
        fetch.return_value = french
        self.assertEqual(get_genre_choices(language="fr-FR"), french)
        self.assertEqual(get_genre_choices(), GENRES)
        self.assertEqual(fetch.call_count, 2)

    @patch("movies.tmdb.get_movie_genres")
    def test_first_access_after_24_hours_refreshes_genres(self, fetch):
        updated = [{"id": 28, "name": "Action"}]
        fetch.side_effect = [GENRES, updated]

        with patch("django.core.cache.backends.locmem.time.time", return_value=100) as clock:
            self.assertEqual(get_genre_choices(), GENRES)
            clock.return_value = 100 + 86_399
            self.assertEqual(get_genre_choices(), GENRES)
            fetch.assert_called_once()

            clock.return_value = 100 + 86_400
            with self.assertRaisesMessage(ValidationError, "Select only valid movie genres."):
                validate_genre_ids(["35"])
            self.assertEqual(get_genre_choices(), updated)
            self.assertEqual(validate_genre_ids(["28"]), [28])
            self.assertEqual(fetch.call_count, 2)

    @patch.dict("os.environ", {"TMDB_READ_ACCESS_TOKEN": "test-token"})
    @patch("movies.tmdb.http.client.HTTPSConnection")
    def test_genre_api_failures_are_retryable_and_stop_discovery(self, connect):
        connection = connect.return_value
        response = connection.getresponse.return_value

        for status, body in (
            (503, b""),
            (200, b"invalid JSON"),
            (200, b'{"genres": [{"id": 35}]}'),
            (200, b'{"genres": []}'),
        ):
            with self.subTest(status=status, body=body):
                response.status = status
                response.read.return_value = body
                with self.assertRaisesMessage(TMDbError, "Movie genres are temporarily unavailable."):
                    discover_by_genres(["35"])

        connection.request.side_effect = TimeoutError
        with self.assertRaisesMessage(TMDbError, "Movie genres are temporarily unavailable."):
            discover_by_genres(["35"])
        connection.request.side_effect = None
        response.read.return_value = json.dumps({"genres": GENRES}).encode()
        self.assertEqual(validate_genre_ids(["35"]), [35])

        self.assertEqual(connection.request.call_count, 6)
        for call in connection.request.call_args_list:
            self.assertEqual(call.args[1], "/3/genre/movie/list?language=en-US")

    @patch("movies.tmdb.get_movie_genres")
    def test_failed_refresh_rejects_expired_catalog_and_retries(self, fetch):
        fetch.side_effect = [GENRES, TMDbError("Timeout"), GENRES]
        with patch("django.core.cache.backends.locmem.time.time", return_value=100) as clock:
            self.assertEqual(validate_genre_ids(["35"]), [35])
            clock.return_value = 100 + 86_400
            with self.assertRaisesMessage(TMDbError, "Movie genres are temporarily unavailable."):
                validate_genre_ids(["35"])
            self.assertEqual(validate_genre_ids(["35"]), [35])
        self.assertEqual(fetch.call_count, 3)

    @patch("movies.tmdb._get_payload")
    def test_discovery_failure_and_empty_results_are_distinct(self, request):
        request.side_effect = [
            {"genres": GENRES},
            TMDbError("Timeout"),
            {"results": [{"id": 1, "title": "Movie"}], "page": 1, "total_pages": 1},
            {"results": [], "page": 1, "total_pages": 0},
        ]
        for _ in range(2):
            with self.assertRaisesMessage(TMDbError, "Movie results are temporarily unavailable."):
                discover_by_genres(["35"])
        self.assertEqual(discover_by_genres(["35"]), [])
