"WebSocket route table connecting the location socket URL to its consumer."

from django.urls import re_path
from locations.consumers import StompLocationConsumer

websocket_urlpatterns = [
    re_path(r"^ws-location/?$", StompLocationConsumer.as_asgi()),
]
