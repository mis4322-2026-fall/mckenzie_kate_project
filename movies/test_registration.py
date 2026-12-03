from unittest.mock import patch
from uuid import uuid4

from django.contrib.auth import SESSION_KEY, get_user_model
from django.contrib.auth.hashers import identify_hasher
from django.test import Client, TestCase
from django.urls import reverse

from .models import WatchlistEntry
from .test_browse import COMEDY, FAMILY_COMEDY, GENRES


class RegistrationTests(TestCase):
    def setUp(self):
        self.url = reverse("register")
        password = f"{uuid4().hex}!"
        self.data = {"username": "new_viewer", "password1": password, "password2": password}
        self.users = get_user_model().objects

    @patch("movies.views.get_genre_choices", return_value=GENRES)
    @patch("movies.tmdb.get_popular_page", return_value=([COMEDY, FAMILY_COMEDY], 1))
    def test_public_registration_and_login_links(self, popular, genres):
        for page in ("welcome", "login"):
            self.assertContains(self.client.get(reverse(page)), f'href="{self.url}"')
        response = self.client.get(self.url)
        self.assertContains(response, f'href="{reverse("login")}"')
        self.assertEqual(self.users.count(), 0)

    @patch("movies.views.get_genre_choices", return_value=GENRES)
    @patch("movies.tmdb.get_popular_page", return_value=([COMEDY, FAMILY_COMEDY], 1))
    def test_registration_hashes_password_and_logs_in_to_populated_dashboard(self, popular, genres):
        response = self.client.post(self.url, self.data)
        self.assertRedirects(response, reverse("dashboard"), fetch_redirect_response=False)
        user = self.users.get()
        self.assertEqual(user.username, self.data["username"])
        self.assertTrue(user.check_password(self.data["password1"]))
        self.assertNotEqual(user.password, self.data["password1"])
        self.assertEqual(identify_hasher(user.password).algorithm, "pbkdf2_sha256")
        self.assertFalse(user.is_staff or user.is_superuser)
        self.assertEqual(self.client.session[SESSION_KEY], str(user.pk))

        dashboard = self.client.get(reverse("dashboard"))
        for content in (COMEDY["title"], FAMILY_COMEDY["title"], "My Watchlist", "Browse by Genre",
                        "Search movies", "Spin the Wheel"):
            self.assertContains(dashboard, content)
        self.assertContains(self.client.get(reverse("watchlist")), "0 saved movies")
        self.assertFalse(WatchlistEntry.objects.filter(user=user).exists())

    def test_duplicate_username(self):
        self.users.create_user(self.data["username"])
        for username in (self.data["username"], self.data["username"].upper()):
            with self.subTest(username=username):
                self.assert_invalid({**self.data, "username": username}, "username", "unique", existing=1)

    def test_mismatched_passwords(self):
        self.assert_invalid({**self.data, "password2": "different"}, "password2", "password_mismatch")

    def test_weak_passwords(self):
        data = {**self.data, "password1": "123", "password2": "123"}
        self.assert_invalid(data, "password2", "password_too_short")

    def test_missing_required_fields(self):
        for field in self.data:
            with self.subTest(field=field):
                self.assert_invalid({**self.data, field: ""}, field, "required")

    def test_csrf_protection(self):
        client = Client(enforce_csrf_checks=True)
        page = client.get(self.url)
        self.assertContains(page, 'name="csrfmiddlewaretoken"')
        self.assertEqual(client.post(self.url, self.data).status_code, 403)
        self.assertEqual(self.users.count(), 0)
        response = client.post(self.url, self.data, HTTP_X_CSRFTOKEN=client.cookies["csrftoken"].value)
        self.assertRedirects(response, reverse("dashboard"), fetch_redirect_response=False)
        self.assertEqual(self.users.count(), 1)

    def assert_invalid(self, data, field, code, *, existing=0):
        response = self.client.post(self.url, data)
        self.assertEqual(response.status_code, 200)
        errors = response.context["form"].errors.as_data()[field]
        error = next((error for error in errors if error.code == code), None)
        self.assertIsNotNone(error, errors)
        self.assertContains(response, error.messages[0])
        self.assertEqual(self.users.count(), existing)
        self.assertNotIn(SESSION_KEY, self.client.session)
