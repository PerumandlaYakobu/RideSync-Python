"Top-level URL router that sends each API path to its Django app."

"""Root URL configuration for RideSync Django backend."""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("customers.urls")),
    path("", include("riders.urls")),
    path("", include("bookings.urls")),
    path("", include("locations.urls")),
]
