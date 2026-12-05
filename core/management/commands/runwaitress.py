"""
python manage.py runwaitress

Starts the Waitress WSGI server. This is what Electron's main.js calls
instead of runserver (which is dev-only). Waitress handles multiple
concurrent requests without locking, which matters for a dealership where
several staff might use the app simultaneously from different machines on
the same local network.
"""
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Start Waitress production server (used by Electron desktop packaging)"

    def add_arguments(self, parser):
        parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
        parser.add_argument("--port", default=8765, type=int, help="Bind port (default: 8765)")
        parser.add_argument("--threads", default=4, type=int, help="Worker threads (default: 4)")

    def handle(self, *args, **options):
        host = options["host"]
        port = options["port"]
        threads = options["threads"]

        self.stdout.write(self.style.SUCCESS(
            f"AutoHub Afghanistan starting on http://{host}:{port}/ with {threads} threads"
        ))

        from waitress import serve
        from autohub.wsgi import application

        serve(application, host=host, port=port, threads=threads)
