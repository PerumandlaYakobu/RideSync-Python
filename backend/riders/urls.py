"Maps rider API paths to their request handlers."

from django.urls import path
from riders import views

urlpatterns = [
    path("rider/register", views.register_rider_view, name="rider-register"),
    path("rider/getrider", views.get_rider_view, name="rider-get"),
    path("rider/deleterider", views.delete_rider_view, name="rider-delete"),
    path("rider/requests", views.get_rider_requests_view, name="rider-requests"),
    path("rider/status", views.update_rider_status_view, name="rider-status"),
]
