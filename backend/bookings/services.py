"Ride lifecycle logic: finds nearby riders in Redis, queues offers, and handles accept/OTP/start/complete/cancel."

import json
import logging
import random

from django.db import transaction
from django.utils import timezone

from bookings.enums import BookingStatus, VehicleType
from bookings.models import Booking
from bookings.serializers import BookingDetailsSerializer, BookingResponseSerializer
from core.redis_client import (
    RIDER_CURRENT_LOCATION_KEY,
    booking_candidates_key,
    booking_request_json_key,
    get_redis_client,
    rider_request_key,
    trip_rider_location_key,
)
from riders.services import update_rider_status

logger = logging.getLogger(__name__)

VEHICLE_FARE_RATES = {
    VehicleType.BIKE: 15.0,
    VehicleType.AUTO: 25.0,
    VehicleType.CAR: 35.0,
}

CANCELLABLE_STATUSES = {
    BookingStatus.CREATED,
    BookingStatus.SEARCHING,
    BookingStatus.RIDER_ASSIGNED,
    BookingStatus.RIDER_ARRIVED,
    BookingStatus.OTP_VERIFIED,
}


def continue_booking(data: dict, customer_id: int) -> dict:
    """Create booking, match nearby riders in Redis GEO (2 km), and push rider requests."""
    vehicle_type = data["vehicleType"]
    distance = float(data["distance"])
    estimated_time = int(data["estimatedTime"])
    otp = random.randint(1000, 9999)
    fare = distance * VEHICLE_FARE_RATES[vehicle_type]

    booking = Booking.objects.create(
        customer_id=customer_id,
        rider_id=0,
        pickup_latitude=float(data["pickupLatitude"]),
        pickup_longitude=float(data["pickupLongitude"]),
        pickup_address=data["pickupAddress"],
        drop_latitude=float(data["dropLatitude"]),
        drop_longitude=float(data["dropLongitude"]),
        drop_address=data["dropAddress"],
        distance=distance,
        estimated_time=float(estimated_time),
        fare=fare,
        otp=otp,
        booking_status=BookingStatus.CREATED,
        created_at=timezone.now(),
    )

    redis_client = get_redis_client()
    matching_riders: list[int] = []
    nearby_members = redis_client.geosearch(
        RIDER_CURRENT_LOCATION_KEY,
        longitude=booking.pickup_longitude,
        latitude=booking.pickup_latitude,
        radius=2,
        unit="km",
    )

    for member in nearby_members or []:
        member_str = str(member)
        parts = member_str.split("_")
        if len(parts) >= 2:
            try:
                candidate_rider_id = int(parts[0])
            except ValueError:
                continue
            candidate_vehicle = parts[1].upper()
            if candidate_vehicle == vehicle_type:
                matching_riders.append(candidate_rider_id)

    booking.booking_status = BookingStatus.SEARCHING
    booking.save(update_fields=["booking_status"])

    request_payload = {
        "bookingId": booking.booking_id,
        "pickupAddress": booking.pickup_address,
        "pickupLatitude": booking.pickup_latitude,
        "pickupLongitude": booking.pickup_longitude,
        "tripdistance": booking.distance,
        "estimateTime": int(booking.estimated_time),
        "fare": booking.fare,
        "vehicleType": vehicle_type,
    }

    try:
        request_json = json.dumps(request_payload, separators=(",", ":"))
        cand_key = booking_candidates_key(booking.booking_id)

        for candidate_rider_id in matching_riders:
            redis_client.rpush(rider_request_key(candidate_rider_id), request_json)
            redis_client.sadd(cand_key, str(candidate_rider_id))

        redis_client.set(booking_request_json_key(booking.booking_id), request_json)
    except Exception:
        logger.exception("Redis push failed for Booking %s", booking.booking_id)

    return BookingResponseSerializer(booking).data


def _remove_booking_request_from_riders(booking_id: int) -> None:
    """Remove a booking request from all candidate riders' pending Redis lists."""
    try:
        redis_client = get_redis_client()
        cand_key = booking_candidates_key(booking_id)
        req_key = booking_request_json_key(booking_id)

        request_json = redis_client.get(req_key)
        candidate_riders = redis_client.smembers(cand_key)

        if request_json is not None and candidate_riders:
            for candidate in candidate_riders:
                redis_client.lrem(rider_request_key(int(candidate)), 0, request_json)

        redis_client.delete(cand_key, req_key)
    except Exception:
        logger.exception("Redis cleanup failed for Booking %s", booking_id)


def _delete_trip_location(booking_id: int) -> None:
    """Delete temporary active-trip location hash from Redis without failing ride lifecycle."""
    try:
        get_redis_client().delete(trip_rider_location_key(booking_id))
    except Exception:
        logger.exception("Unable to delete active trip location for Booking %s", booking_id)


@transaction.atomic
def accept_booking(booking_id: int, rider_id: int) -> tuple[int, str, str]:
    """Atomically assign a rider to a SEARCHING booking to prevent double-accept races."""
    updated_rows = Booking.objects.filter(
        booking_id=booking_id,
        rider_id=0,
        booking_status=BookingStatus.SEARCHING,
    ).update(
        rider_id=rider_id,
        booking_status=BookingStatus.RIDER_ASSIGNED,
        accepted_at=timezone.now(),
    )

    if updated_rows == 1:
        update_rider_status(rider_id, "BUSY")
        _remove_booking_request_from_riders(booking_id)
        return (
            200,
            "Ride accepted successfully",
            f"Booking {booking_id} assigned to Rider {rider_id}",
        )

    return (
        409,
        "Ride already accepted by another rider",
        f"Booking {booking_id} is no longer available",
    )


@transaction.atomic
def rider_arrived(booking_id: int, rider_id: int) -> tuple[int, str, str]:
    """Transition booking from RIDER_ASSIGNED to RIDER_ARRIVED."""
    updated_rows = Booking.objects.filter(
        booking_id=booking_id,
        rider_id=rider_id,
        booking_status=BookingStatus.RIDER_ASSIGNED,
    ).update(booking_status=BookingStatus.RIDER_ARRIVED)

    if updated_rows == 1:
        return (
            200,
            "Rider arrived at pickup successfully",
            f"Rider {rider_id} arrived for Booking {booking_id}",
        )

    return (
        409,
        "Rider arrival cannot be updated",
        f"Booking {booking_id} is not assigned to Rider {rider_id} or is not in RIDER_ASSIGNED status",
    )


@transaction.atomic
def verify_otp(booking_id: int, rider_id: int, otp: int) -> tuple[int, str, str]:
    """Verify 4-digit OTP and transition RIDER_ARRIVED -> OTP_VERIFIED."""
    updated_rows = Booking.objects.filter(
        booking_id=booking_id,
        rider_id=rider_id,
        otp=otp,
        booking_status=BookingStatus.RIDER_ARRIVED,
    ).update(booking_status=BookingStatus.OTP_VERIFIED)

    if updated_rows == 1:
        return (
            200,
            "OTP verified successfully",
            f"OTP verified for Booking {booking_id} and Rider {rider_id}",
        )

    return (
        400,
        "OTP verification failed",
        "Invalid OTP, rider, booking, or booking status",
    )


@transaction.atomic
def start_ride(booking_id: int, rider_id: int) -> tuple[int, str, str]:
    """Start ride and transition OTP_VERIFIED -> STARTED."""
    updated_rows = Booking.objects.filter(
        booking_id=booking_id,
        rider_id=rider_id,
        booking_status=BookingStatus.OTP_VERIFIED,
    ).update(
        booking_status=BookingStatus.STARTED,
        started_at=timezone.now(),
    )

    if updated_rows == 1:
        return (
            200,
            "Ride started successfully",
            f"Booking {booking_id} started with Rider {rider_id}",
        )

    return (
        409,
        "Ride cannot be started",
        f"Booking {booking_id} is not OTP_VERIFIED for Rider {rider_id}",
    )


@transaction.atomic
def complete_ride(booking_id: int, rider_id: int) -> tuple[int, str, str]:
    """Complete a STARTED ride, release rider to AVAILABLE, and clean up trip Redis key."""
    updated_rows = Booking.objects.filter(
        booking_id=booking_id,
        rider_id=rider_id,
        booking_status=BookingStatus.STARTED,
    ).update(
        booking_status=BookingStatus.COMPLETED,
        completed_at=timezone.now(),
    )

    if updated_rows == 1:
        update_rider_status(rider_id, "AVAILABLE")
        _delete_trip_location(booking_id)
        return (
            200,
            "Ride completed successfully",
            f"Booking {booking_id} completed by Rider {rider_id}",
        )

    return (
        409,
        "Ride cannot be completed",
        f"Booking {booking_id} is not STARTED for Rider {rider_id}",
    )


@transaction.atomic
def cancel_ride(booking_id: int) -> tuple[int, str, str]:
    """Cancel a booking prior to STARTED, release any assigned rider, and clean Redis."""
    booking = Booking.objects.filter(booking_id=booking_id).first()
    if booking is None:
        return 404, "Booking not found", f"Booking {booking_id} does not exist"

    current_status = booking.booking_status
    if current_status not in CANCELLABLE_STATUSES:
        return (
            409,
            "Ride cannot be cancelled",
            f"Booking {booking_id} is currently {current_status}",
        )

    updated_rows = Booking.objects.filter(
        booking_id=booking_id,
        booking_status=current_status,
    ).update(
        booking_status=BookingStatus.CANCELLED,
        cancelled_at=timezone.now(),
    )

    if updated_rows != 1:
        return (
            409,
            "Ride cancellation failed",
            "Booking status changed. Please try again.",
        )

    if booking.rider_id > 0:
        update_rider_status(booking.rider_id, "AVAILABLE")

    _remove_booking_request_from_riders(booking_id)
    _delete_trip_location(booking_id)

    return (
        200,
        "Ride cancelled successfully",
        f"Booking {booking_id} has been cancelled",
    )


def get_booking_details(booking_id: int) -> tuple[int, str, dict | None]:
    """Fetch complete booking details by ID."""
    booking = Booking.objects.filter(booking_id=booking_id).first()
    if booking is None:
        return 404, "Booking not found", None
    return 200, "Booking details fetched successfully", BookingDetailsSerializer(booking).data
