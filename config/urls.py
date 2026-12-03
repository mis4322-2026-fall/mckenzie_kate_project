from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path
from movies import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", views.welcome, name="welcome"),
    path("accounts/login/", auth_views.LoginView.as_view(), name="login"),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("movies/browse/", views.browse, name="browse"),
    path("movies/search/", views.movie_search, name="movie_search"),
    path("movies/roulette/spin/", views.roulette_spin, name="roulette_spin"),
    path("movies/<int:tmdb_id>/", views.movie_detail, name="movie_detail"),
    path("dashboard/", views.dashboard, name="dashboard"),
]
