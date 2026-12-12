"Shared Redis connection and key builders for rider requests, GEO locations, and active trip coordinates."

"""Redis client singleton and RideSync key helpers."""

import threading
from typing import Any

import redis
from django.conf import settings

RIDER_CURRENT_LOCATION_KEY = "RIDERCURRENTLOCATION"

_lock = threading.Lock()
_redis_client: Any = None


def rider_request_key(rider_id: int) -> str:
    return f"RIDER_REQUEST:{rider_id}"


def booking_candidates_key(booking_id: int) -> str:
    return f"BOOKING_CANDIDATES:{booking_id}"


def booking_request_json_key(booking_id: int) -> str:
    return f"BOOKING_REQUEST_JSON:{booking_id}"


def trip_rider_location_key(booking_id: int) -> str:
    return f"TRIP_RIDER_LOCATION:{booking_id}"


def get_redis_client() -> Any:
    """Return a shared Redis client configured with UTF-8 string decoding."""
    global _redis_client
    if _redis_client is None:
        with _lock:
            if _redis_client is None:
                _redis_client = redis.Redis(
                    host=settings.REDIS_HOST,
                    port=settings.REDIS_PORT,
                    db=settings.REDIS_DB,
                    password=settings.REDIS_PASSWORD,
                    decode_responses=True,
                )
    return _redis_client


def set_redis_client(client: Any) -> None:
    """Override the Redis client (primarily for automated tests)."""
    global _redis_client
    with _lock:
        _redis_client = client
