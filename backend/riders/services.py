"Rider operations: register profiles, change availability, read queued requests, and clean up locations."

import json
from typing import Any

from django.db import transaction
from django.utils import timezone

from core.exceptions import ApiDomainError
from core.redis_client import (
    RIDER_CURRENT_LOCATION_KEY,
    get_redis_client,
    rider_request_key,
)
from riders.models import Rider, RiderStatus, Vehicle
from riders.serializers import RiderOutputSerializer


@transaction.atomic
def register_rider(validated_data: dict) -> dict:
    """Register a rider and vehicle if email and phone do not already exist."""
    email = validated_data["email"]
    phone = validated_data["phone"]

    if Rider.objects.filter(email=email).exists() or Rider.objects.filter(phone=phone).exists():
        raise ApiDomainError(208, "Rider already exists", None)

    vehicle_data = validated_data["vehicle"]
    vehicle = Vehicle.objects.create(
        vehicle_number=vehicle_data["vehicleNumber"],
        vehicle_type=vehicle_data["vehicleType"],
        vehicle_capacity=vehicle_data["vehicleCapacity"],
        brand=vehicle_data["brand"],
        model=vehicle_data["model"],
        color=vehicle_data["color"],
    )

    now = timezone.now()
    rider = Rider.objects.create(
        name=validated_data["name"],
        email=email,
        phone=phone,
        driving_license_number=validated_data["drivingLicenseNumber"],
        wallet_balance=0.0,
        average_rating=0.0,
        status=RiderStatus.OFFLINE,
        created_at=now,
        updated_at=now,
        vehicle=vehicle,
    )
    return RiderOutputSerializer(rider).data


def get_rider_by_id(rider_id: int) -> dict:
    """Fetch a rider by ID with linked vehicle details."""
    rider = Rider.objects.select_related("vehicle").filter(rider_id=rider_id).first()
    if rider is None:
        raise ApiDomainError(404, "Rider not found", "No rider")
    return RiderOutputSerializer(rider).data


def update_rider_status(rider_id: int, status: str) -> tuple[str, dict]:
    """Update rider status (OFFLINE, AVAILABLE, BUSY) and evict BUSY riders from Redis GEO."""
    rider = Rider.objects.select_related("vehicle").filter(rider_id=rider_id).first()
    if rider is None:
        raise ApiDomainError(404, "Rider not found", "No rider")

    updated_status = status.strip().upper()
    rider.status = updated_status
    rider.updated_at = timezone.now()
    rider.save(update_fields=["status", "updated_at"])

    if updated_status == RiderStatus.BUSY:
        vehicle_type = str(rider.vehicle.vehicle_type).upper()
        redis_member = f"{rider_id}_{vehicle_type}"
        get_redis_client().zrem(RIDER_CURRENT_LOCATION_KEY, redis_member)

    return updated_status, RiderOutputSerializer(rider).data


@transaction.atomic
def delete_rider_by_id(rider_id: int) -> dict:
    """Delete a rider and its linked vehicle."""
    rider = Rider.objects.select_related("vehicle").filter(rider_id=rider_id).first()
    if rider is None:
        raise ApiDomainError(404, "Rider not found", "No rider")

    serialized = RiderOutputSerializer(rider).data
    rider.delete()
    return serialized


def get_ride_requests(rider_id: int) -> list[Any]:
    """Read pending booking request payloads for a rider from Redis."""
    raw_items = get_redis_client().lrange(rider_request_key(rider_id), 0, -1)
    parsed_items: list[Any] = []
    for item in raw_items:
        if isinstance(item, str):
            try:
                parsed_items.append(json.loads(item))
            except json.JSONDecodeError:
                parsed_items.append(item)
        else:
            parsed_items.append(item)
    return parsed_items
