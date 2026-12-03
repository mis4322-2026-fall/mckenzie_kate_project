from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import Client, TestCase
from django.urls import reverse

from . import tmdb
from .models import WatchlistEntry


MOVIE = {
    "id": 268, "title": "Batman", "genres": [],
    "release_date": "1989-06-23", "vote_average": 7.2,
    "poster_path": "/batman.jpg",
}


class WatchlistTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.viewer = get_user_model().objects.create_user("viewer")
        cls.other = get_user_model().objects.create_user("other")

    def setUp(self):
        self.client.force_login(self.viewer)
        self.list_url = reverse("watchlist")
        self.add_url = reverse("watchlist_add")
        self.detail_url = reverse("movie_detail", args=[MOVIE["id"]])
        details = patch("movies.tmdb.get_movie_details", return_value=MOVIE)
        self.details = details.start()
        self.addCleanup(details.stop)
        recommendations = patch("movies.tmdb.get_movie_recommendations", return_value=[])
        recommendations.start()
        self.addCleanup(recommendations.stop)

    def save_movie(self, client=None):
        return (client or self.client).post(
            self.add_url, {"tmdb_movie_id": MOVIE["id"], "title_snapshot": "Untrusted title"},
            headers={"Accept": "application/json"},
        )

    def test_save_and_remove_from_details(self):
        detail = self.client.get(self.detail_url)
        self.assertContains(detail, f"<title>{MOVIE['title']} | Movie Finder</title>")
        self.assertContains(detail, 'src="/static/movies/watchlist.js"', count=1)
        self.assertContains(detail, 'aria-pressed="false"')
        saved = self.save_movie()
        self.assertEqual(saved.status_code, 200)
        entry = WatchlistEntry.objects.get()
        self.assertEqual(entry.user, self.viewer)
        self.assertEqual(entry.title_snapshot, MOVIE["title"])
        self.assertIsNotNone(entry.saved_at)
        detail = self.client.get(self.detail_url)
        self.assertContains(detail, 'aria-pressed="true"')
        self.assertContains(detail, "Remove from My Watchlist")
        removed = self.client.post(saved.json()["remove_url"], headers={"Accept": "application/json"})
        self.assertEqual(removed.json(), {"remove_url": None})
        self.assertFalse(WatchlistEntry.objects.exists())
        self.assertContains(self.client.get(self.detail_url), 'aria-pressed="false"')

    def test_duplicate_save_and_sqlite_constraint(self):
        first = self.save_movie()
        self.details.side_effect = tmdb.TMDbError()
        second = self.save_movie()
        self.assertEqual(first.json(), second.json())
        self.assertEqual(WatchlistEntry.objects.count(), 1)
        with self.assertRaises(IntegrityError), transaction.atomic():
            WatchlistEntry.objects.create(
                user=self.viewer, tmdb_movie_id=MOVIE["id"], title_snapshot=MOVIE["title"]
            )

    def test_persistence_across_sessions(self):
        self.save_movie()
        self.client.post(reverse("logout"))
        self.assertRedirects(self.client.get(self.list_url), reverse("login") + "?next=/watchlist/")
        new_session = Client()
        new_session.force_login(self.viewer)
        page = new_session.get(self.list_url)
        for text in ("1 saved movie", "Batman", "1989", "7.2/10", "/batman.jpg", self.detail_url):
            self.assertContains(page, text)

    def test_user_isolation_and_owner_checked_removal(self):
        remove_url = self.save_movie().json()["remove_url"]
        self.client.force_login(self.other)
        self.assertContains(self.client.get(self.list_url), "0 saved movies")
        self.assertNotContains(self.client.get(self.list_url), "Batman")
        self.assertContains(self.client.get(self.detail_url), 'aria-pressed="false"')
        self.assertEqual(self.client.post(remove_url).status_code, 404)
        other_remove = self.save_movie().json()["remove_url"]
        self.assertNotEqual(remove_url, other_remove)
        self.assertRedirects(self.client.post(other_remove), self.list_url)
        self.assertContains(self.client.get(self.list_url), "0 saved movies")
        self.assertEqual(WatchlistEntry.objects.get().user, self.viewer)

    def test_empty_watchlist_and_navigation(self):
        page = self.client.get(self.list_url)
        for text in ("My Watchlist", "Keep track of the movies you want to watch.",
                     "Your watchlist is empty.", "Discover movies", 'aria-current="page"'):
            self.assertContains(page, text)

    def test_tmdb_outage_preserves_title_and_allows_removal(self):
        remove_url = self.save_movie().json()["remove_url"]
        self.details.side_effect = tmdb.TMDbError()
        page = self.client.get(self.list_url)
        self.assertContains(page, "Batman")
        self.assertContains(page, "Poster unavailable")
        self.assertContains(page, "Some movie details are unavailable")
        self.assertContains(self.client.get(self.detail_url), 'aria-pressed="true"', status_code=503)
        self.assertRedirects(self.client.post(remove_url), self.list_url)

    def test_invalid_or_failed_tmdb_save(self):
        self.assertEqual(self.client.post(self.add_url, {"tmdb_movie_id": 0}).status_code, 400)
        self.details.side_effect = tmdb.TMDbNotFound()
        self.assertEqual(self.save_movie().status_code, 404)
        self.details.side_effect = tmdb.TMDbError()
        self.assertEqual(self.save_movie().status_code, 503)
        self.assertFalse(WatchlistEntry.objects.exists())

    def test_missing_and_malformed_poster(self):
        self.save_movie()
        for poster in (None, "https://invalid.example/batman.jpg"):
            with self.subTest(poster=poster):
                self.details.return_value = {**MOVIE, "poster_path": poster}
                page = self.client.get(self.list_url)
                self.assertContains(page, "Poster unavailable")
                self.assertNotContains(page, 'alt="Poster for Batman"')

    def test_authentication_post_and_csrf(self):
        remove_url = self.save_movie().json()["remove_url"]
        anonymous = Client()
        self.assertEqual(anonymous.get(self.list_url).status_code, 302)
        for url in (self.add_url, remove_url):
            self.assertEqual(anonymous.post(url).status_code, 302)
            self.assertEqual(self.client.get(url).status_code, 405)

        protected = Client(enforce_csrf_checks=True)
        self.assertEqual(protected.post(remove_url).status_code, 403)
        protected.force_login(self.viewer)
        self.assertEqual(self.save_movie(protected).status_code, 403)
        self.assertEqual(protected.post(remove_url).status_code, 403)
        protected.get(self.list_url)
        csrf = {"csrfmiddlewaretoken": protected.cookies["csrftoken"].value}
        self.assertRedirects(protected.post(remove_url, csrf), self.list_url)
        self.assertRedirects(
            protected.post(self.add_url, {**csrf, "tmdb_movie_id": MOVIE["id"]}),
            self.detail_url,
        )
