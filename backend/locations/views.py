"Location API boundary: validates search, route, geocoding, and coordinate requests before calling services."

from rest_framework.decorators import api_view
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from core.params import parse_float_param
from core.responses import api_response
from locations.serializers import (
    FareEstimationRequestSerializer,
    RiderLocationRequestSerializer,
    TripRiderLocationRequestSerializer,
)
from locations.services import (
    fare_estimation,
    find_destination_location,
    get_trip_route,
    reverse_geocode,
    update_location,
    update_trip_rider_location,
)


@api_view(["GET"])
def find_destination_location_view(request):
    skey = request.query_params.get("skey")
    if skey is None:
        raise ValidationError({"skey": "skey query parameter is required"})
    data = find_destination_location(skey)
    return api_response(202, "Location Found Successfully", data)


@api_view(["GET", "POST"])
def fare_estimate_view(request):
    payload = request.data if request.data else request.query_params
    serializer = FareEstimationRequestSerializer(data=payload)
    serializer.is_valid(raise_exception=True)
    data = fare_estimation(serializer.validated_data)
    return api_response(202, "Fare estimated successfully.", data)


@api_view(["POST"])
def update_rider_location_view(request):
    serializer = RiderLocationRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    update_location(serializer.validated_data)
    return Response(status=200)


@api_view(["POST"])
def update_trip_rider_location_view(request):
    serializer = TripRiderLocationRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = update_trip_rider_location(serializer.validated_data)
    return api_response(200, "Trip rider location updated successfully", data)


@api_view(["GET"])
def get_trip_route_view(request):
    rider_lat = parse_float_param(request, "riderLatitude")
    rider_lon = parse_float_param(request, "riderLongitude")
    pickup_lat = parse_float_param(request, "pickupLatitude")
    pickup_lon = parse_float_param(request, "pickupLongitude")
    data = get_trip_route(rider_lat, rider_lon, pickup_lat, pickup_lon)
    return api_response(200, "Trip route found successfully", data)


@api_view(["GET"])
def reverse_geocode_view(request):
    latitude = parse_float_param(request, "latitude")
    longitude = parse_float_param(request, "longitude")
    address = reverse_geocode(latitude, longitude)
    return api_response(200, "Location address found successfully", address)
