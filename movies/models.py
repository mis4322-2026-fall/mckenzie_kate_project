from django.conf import settings
from django.db import models


class WatchlistEntry(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    tmdb_movie_id = models.PositiveIntegerField()
    title_snapshot = models.CharField(max_length=500)
    saved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-saved_at", "-pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "tmdb_movie_id"], name="unique_watchlist_user_movie"
            )
        ]

    def __str__(self):
        return self.title_snapshot
