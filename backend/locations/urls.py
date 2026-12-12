"Maps location API paths to their request handlers."

from django.urls import path
from locations import views

urlpatterns = [
    path(
        "location/findDestinationLocation",
        views.find_destination_location_view,
        name="location-find-destination",
    ),
    path(
        "location/fare-estimate",
        views.fare_estimate_view,
        name="location-fare-estimate",
    ),
    path(
        "location/rider/updatecuuloc",
        views.update_rider_location_view,
        name="location-rider-update",
    ),
    path(
        "location/trip/rider-location",
        views.update_trip_rider_location_view,
        name="location-trip-rider",
    ),
    path(
        "location/trip/route",
        views.get_trip_route_view,
        name="location-trip-route",
    ),
    path(
        "location/reverse-geocode",
        views.reverse_geocode_view,
        name="location-reverse-geocode",
    ),
]
