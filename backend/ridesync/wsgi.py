"WSGI entry point for servers that host the HTTP-only Django application."

"""WSGI config for RideSync project."""

import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "ridesync.settings")
application = get_wsgi_application()
