"ASGI entry point that routes HTTP requests to Django and WebSocket requests to the STOMP location consumer."

"""ASGI config for RideSync project (HTTP + WebSocket/STOMP)."""

import os
from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "ridesync.settings")
django_asgi_app = get_asgi_application()

from channels.routing import ProtocolTypeRouter, URLRouter
from channels.security.websocket import OriginValidator
from django.conf import settings
import locations.routing

application = ProtocolTypeRouter(
    {
        "http": django_asgi_app,
        "websocket": OriginValidator(
            URLRouter(locations.routing.websocket_urlpatterns),
            settings.CORS_ALLOWED_ORIGINS + ["http://localhost:8000", "http://127.0.0.1:8000"],
        ),
    }
)
