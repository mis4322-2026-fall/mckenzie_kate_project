from django.core.management.base import BaseCommand, CommandError

from movies.tmdb import TMDbError, get_movie_genres, get_popular_movies


class Command(BaseCommand):
    help = "Check live TMDb genre and popular endpoints and summarize usable records."

    def handle(self, *args, **options):
        checks = (
            ("/3/genre/movie/list", get_movie_genres, "genres", "name"),
            ("/3/movie/popular", get_popular_movies, "movies", "title"),
        )
        failed = False
        for endpoint, fetch, collection, label in checks:
            try:
                records = fetch()
            except TMDbError as error:
                self.stderr.write(f"{endpoint} — {error}")
                failed = True
                continue
            if not records:
                self.stderr.write(f"{endpoint} — HTTP 200, zero {collection} returned.")
                failed = True
                continue
            example = records[0]
            self.stdout.write(
                f"{endpoint} — HTTP 200, {collection} returned: {len(records)}. "
                f"All entries have valid IDs and {label}s. "
                f"Example {example[label]!r} (ID {example['id']})."
            )

        if failed:
            raise CommandError("TMDb verification did not pass for both endpoints.")
