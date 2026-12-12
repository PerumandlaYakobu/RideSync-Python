"Location operations: calls LocationIQ, estimates routes/fare, stores rider coordinates, and publishes live updates."

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.conf import settings
import httpx

from core.exceptions import ApiDomainError
from core.redis_client import (
    RIDER_CURRENT_LOCATION_KEY,
    get_redis_client,
    trip_rider_location_key,
)
from locations.consumers import trip_location_group


def _fetch_locationiq_json(url: str, params: dict) -> dict | list:
    """Perform a LocationIQ GET request with consistent timeout and error handling."""
    try:
        response = httpx.get(url, params=params, timeout=10.0)
        response.raise_for_status()
        return response.json()
    except httpx.HTTPStatusError as exc:
        raise ApiDomainError(
            exc.response.status_code,
            "Location provider request failed",
            str(exc),
        ) from exc
    except httpx.HTTPError as exc:
        raise ApiDomainError(
            502,
            "Unable to reach location provider",
            str(exc),
        ) from exc


def find_destination_location(skey: str) -> list[dict]:
    """Search Indian locations via LocationIQ autocomplete."""
    if len(skey) < 3:
        raise ApiDomainError(404, "No location with given details", "Location Not found")

    raw_results = _fetch_locationiq_json(
        "https://api.locationiq.com/v1/autocomplete",
        {
            "key": settings.LOCATIONIQ_AUTOCOMPLETE_KEY,
            "q": skey,
            "limit": 5,
            "dedupe": 1,
        },
    )

    locations: list[dict] = []
    for obj in raw_results or []:
        address = obj.get("address")
        dto = {
            "displayName": obj.get("display_name"),
            "city": None,
            "pinCode": None,
            "subrub": None,
            "country": None,
            "state": None,
            "latitude": float(obj["lat"]),
            "longtitude": float(obj["lon"]),
        }

        if address is not None:
            country = address.get("country")
            if country and str(country).lower() == "india":
                dto["city"] = address.get("city")
                dto["subrub"] = address.get("suburb")
                dto["country"] = country
                dto["state"] = address.get("state")
                dto["pinCode"] = address.get("postcode")
                locations.append(dto)
            else:
                raise ApiDomainError(
                    417,
                    "No locations found in India. Please search for an Indian location.",
                    "Location outside india",
                )

    return locations


def fare_estimation(data: dict) -> dict:
    """Calculate driving distance, ETA, and per-vehicle fares via LocationIQ."""
    url = (
        f"https://us1.locationiq.com/v1/directions/driving/"
        f"{data['pickUpLongitude']},{data['pickUpLatitude']};"
        f"{data['dropUpLongitude']},{data['dropUpLatitude']}"
    )
    result = _fetch_locationiq_json(
        url,
        {
            "key": settings.LOCATIONIQ_FARE_KEY,
            "steps": "true",
            "alternatives": "true",
            "geometries": "polyline",
            "overview": "full",
        },
    )

    routes = result.get("routes") or []
    if not routes:
        raise ApiDomainError(404, "No route found between pickup and drop", None)

    route = routes[0]
    distance = round((float(route["distance"]) / 1000.0) * 100.0) / 100.0
    duration = float(route["duration"]) / 60.0
    est_minutes = int(duration)

    vehicles = [
        {
            "vehicleType": "BIKE",
            "farePerKm": 10.0,
            "totalFare": float(round(distance * 10.0)),
            "estimatedTime": est_minutes,
        },
        {
            "vehicleType": "AUTO",
            "farePerKm": 20.0,
            "totalFare": float(round(distance * 20.0)),
            "estimatedTime": est_minutes,
        },
        {
            "vehicleType": "CAR",
            "farePerKm": 30.0,
            "totalFare": float(round(distance * 30.0)),
            "estimatedTime": est_minutes,
        },
    ]

    return {
        "pickUpAddress": data["pickUpAddress"],
        "dropUpAddress": data["dropAddress"],
        "distance": distance,
        "estimatedTime": est_minutes,
        "vehicleOptions": vehicles,
    }


def update_location(data: dict) -> None:
    """Store available rider coordinates in Redis GEO set RIDERCURRENTLOCATION."""
    member = f"{data['riderId']}_{data['vehicleType'].strip().upper()}"
    get_redis_client().geoadd(
        RIDER_CURRENT_LOCATION_KEY,
        [float(data["longitude"]), float(data["latitude"]), member],
    )


def update_trip_rider_location(data: dict) -> dict:
    """Persist active trip rider location in Redis Hash and broadcast via STOMP/Channels."""
    booking_id = int(data["bookingId"])
    payload = {
        "bookingId": booking_id,
        "riderId": int(data["riderId"]),
        "latitude": float(data["latitude"]),
        "longitude": float(data["longitude"]),
    }

    redis_key = trip_rider_location_key(booking_id)
    get_redis_client().hset(
        redis_key,
        mapping={
            "bookingId": str(payload["bookingId"]),
            "riderId": str(payload["riderId"]),
            "latitude": str(payload["latitude"]),
            "longitude": str(payload["longitude"]),
        },
    )

    channel_layer = get_channel_layer()
    if channel_layer is not None:
        topic = f"/topic/booking/{booking_id}/rider-location"
        async_to_sync(channel_layer.group_send)(
            trip_location_group(booking_id),
            {
                "type": "rider.location",
                "destination": topic,
                "payload": payload,
            },
        )

    return payload


def get_trip_route(
    rider_latitude: float,
    rider_longitude: float,
    pickup_latitude: float,
    pickup_longitude: float,
) -> dict:
    """Fetch GeoJSON route from LocationIQ and convert [lon, lat] -> [lat, lon] for Leaflet."""
    url = (
        f"https://us1.locationiq.com/v1/directions/driving/"
        f"{rider_longitude},{rider_latitude};{pickup_longitude},{pickup_latitude}"
    )
    result = _fetch_locationiq_json(
        url,
        {
            "key": settings.LOCATIONIQ_ROUTE_KEY,
            "steps": "false",
            "alternatives": "false",
            "geometries": "geojson",
            "overview": "full",
        },
    )

    routes = result.get("routes") or []
    if not routes:
        raise ApiDomainError(404, "No route found", None)

    first_route = routes[0]
    distance = round((float(first_route["distance"]) / 1000.0) * 100.0) / 100.0
    estimated_time = round((float(first_route["duration"]) / 60.0) * 100.0) / 100.0

    coordinates = (first_route.get("geometry") or {}).get("coordinates") or []
    route_points = [[float(coord[1]), float(coord[0])] for coord in coordinates]

    return {
        "routePoints": route_points,
        "distance": distance,
        "estimatedTime": estimated_time,
    }


def reverse_geocode(latitude: float, longitude: float) -> str | None:
    """Convert latitude/longitude into a readable address via LocationIQ."""
    result = _fetch_locationiq_json(
        "https://us1.locationiq.com/v1/reverse",
        {
            "key": settings.LOCATIONIQ_REVERSE_KEY,
            "lat": latitude,
            "lon": longitude,
            "format": "json",
        },
    )
    return result.get("display_name")
