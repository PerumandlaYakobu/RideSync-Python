"Validates coordinates and location-service request fields before processing."

import re
from rest_framework import serializers


class FareEstimationRequestSerializer(serializers.Serializer):
    pickUpLatitude = serializers.FloatField(
        min_value=-90.0,
        max_value=90.0,
        error_messages={
            "min_value": "Pickup latitude must be between -90 and 90",
            "max_value": "Pickup latitude must be between -90 and 90",
        },
    )
    pickUpLongitude = serializers.FloatField(
        min_value=-180.0,
        max_value=180.0,
        error_messages={
            "min_value": "Pickup longitude must be between -180 and 180",
            "max_value": "Pickup longitude must be between -180 and 180",
        },
    )
    dropUpLatitude = serializers.FloatField(
        min_value=-90.0,
        max_value=90.0,
        error_messages={
            "min_value": "Drop latitude must be between -90 and 90",
            "max_value": "Drop latitude must be between -90 and 90",
        },
    )
    dropUpLongitude = serializers.FloatField(
        min_value=-180.0,
        max_value=180.0,
        error_messages={
            "min_value": "Drop longitude must be between -180 and 180",
            "max_value": "Drop longitude must be between -180 and 180",
        },
    )
    pickUpAddress = serializers.CharField(
        max_length=200,
        allow_blank=False,
        trim_whitespace=True,
        error_messages={
            "blank": "Pickup address is required",
            "required": "Pickup address is required",
            "max_length": "Pickup address must not exceed 200 characters",
        },
    )
    dropAddress = serializers.CharField(
        max_length=200,
        allow_blank=False,
        trim_whitespace=True,
        error_messages={
            "blank": "Drop address is required",
            "required": "Drop address is required",
            "max_length": "Drop address must not exceed 200 characters",
        },
    )


class RiderLocationRequestSerializer(serializers.Serializer):
    riderId = serializers.IntegerField(
        min_value=1,
        error_messages={
            "required": "Rider ID must be greater than 0",
            "min_value": "Rider ID must be greater than 0",
        },
    )
    vehicleType = serializers.CharField(
        allow_blank=False,
        trim_whitespace=True,
        error_messages={
            "blank": "Vehicle type is required",
            "required": "Vehicle type is required",
        },
    )
    latitude = serializers.FloatField(
        min_value=-90.0,
        max_value=90.0,
        error_messages={
            "min_value": "Latitude must be between -90 and 90",
            "max_value": "Latitude must be between -90 and 90",
        },
    )
    longitude = serializers.FloatField(
        min_value=-180.0,
        max_value=180.0,
        error_messages={
            "min_value": "Longitude must be between -180 and 180",
            "max_value": "Longitude must be between -180 and 180",
        },
    )

    def validate_vehicleType(self, value: str) -> str:
        if not re.fullmatch(r"(?i)(BIKE|AUTO|CAR)", value.strip()):
            raise serializers.ValidationError("Vehicle type must be BIKE, AUTO or CAR")
        return value.strip().upper()


class TripRiderLocationRequestSerializer(serializers.Serializer):
    bookingId = serializers.IntegerField(
        min_value=1,
        error_messages={
            "required": "Booking ID is required",
            "null": "Booking ID is required",
            "min_value": "Booking ID must be greater than 0",
        },
    )
    riderId = serializers.IntegerField(
        min_value=1,
        error_messages={
            "required": "Rider ID is required",
            "null": "Rider ID is required",
            "min_value": "Rider ID must be greater than 0",
        },
    )
    latitude = serializers.FloatField(
        min_value=-90.0,
        max_value=90.0,
        error_messages={
            "required": "Latitude is required",
            "null": "Latitude is required",
            "min_value": "Latitude must be between -90 and 90",
            "max_value": "Latitude must be between -90 and 90",
        },
    )
    longitude = serializers.FloatField(
        min_value=-180.0,
        max_value=180.0,
        error_messages={
            "required": "Longitude is required",
            "null": "Longitude is required",
            "min_value": "Longitude must be between -180 and 180",
            "max_value": "Longitude must be between -180 and 180",
        },
    )
