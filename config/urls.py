from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path
from movies import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", views.welcome, name="welcome"),
    path("accounts/register/", views.register, name="register"),
    path("accounts/login/", auth_views.LoginView.as_view(authentication_form=views.LoginForm), name="login"),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("movies/browse/", views.browse, name="browse"),
    path("movies/search/", views.movie_search, name="movie_search"),
    path("movies/roulette/spin/", views.roulette_spin, name="roulette_spin"),
    path("movies/<int:tmdb_id>/", views.movie_detail, name="movie_detail"),
    path("watchlist/", views.watchlist, name="watchlist"),
    path("watchlist/add/", views.watchlist_add, name="watchlist_add"),
    path("watchlist/<int:entry_id>/remove/", views.watchlist_remove, name="watchlist_remove"),
    path("dashboard/", views.dashboard, name="dashboard"),
]
