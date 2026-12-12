"Validates booking commands and shapes booking details and responses."

from rest_framework import serializers
from bookings.enums import VehicleType
from bookings.models import Booking


class ContinueBookingReqSerializer(serializers.Serializer):
    pickupLatitude = serializers.FloatField(
        min_value=-90.0,
        max_value=90.0,
        error_messages={
            "min_value": "Pickup latitude must be between -90 and 90",
            "max_value": "Pickup latitude must be between -90 and 90",
        },
    )
    pickupLongitude = serializers.FloatField(
        min_value=-180.0,
        max_value=180.0,
        error_messages={
            "min_value": "Pickup longitude must be between -180 and 180",
            "max_value": "Pickup longitude must be between -180 and 180",
        },
    )
    pickupAddress = serializers.CharField(
        max_length=200,
        allow_blank=False,
        trim_whitespace=True,
        error_messages={
            "blank": "Pickup address is required",
            "required": "Pickup address is required",
            "max_length": "Pickup address must not exceed 200 characters",
        },
    )
    dropLatitude = serializers.FloatField(
        min_value=-90.0,
        max_value=90.0,
        error_messages={
            "min_value": "Drop latitude must be between -90 and 90",
            "max_value": "Drop latitude must be between -90 and 90",
        },
    )
    dropLongitude = serializers.FloatField(
        min_value=-180.0,
        max_value=180.0,
        error_messages={
            "min_value": "Drop longitude must be between -180 and 180",
            "max_value": "Drop longitude must be between -180 and 180",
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
    distance = serializers.FloatField(
        error_messages={"required": "Distance must be greater than 0"},
    )
    estimatedTime = serializers.IntegerField(
        min_value=1,
        error_messages={
            "required": "Estimated time must be greater than 0",
            "min_value": "Estimated time must be greater than 0",
        },
    )
    vehicleType = serializers.ChoiceField(
        choices=VehicleType.choices,
        error_messages={
            "required": "Vehicle type is required",
            "null": "Vehicle type is required",
            "invalid_choice": "Vehicle type must be AUTO, BIKE or CAR",
        },
    )

    def validate_distance(self, value: float) -> float:
        if value <= 0:
            raise serializers.ValidationError("Distance must be greater than 0")
        return value


class BookingResponseSerializer(serializers.ModelSerializer):
    bookingId = serializers.IntegerField(source="booking_id")
    pickupAddress = serializers.CharField(source="pickup_address")
    dropAddress = serializers.CharField(source="drop_address")
    bookingStatus = serializers.CharField(source="booking_status")

    class Meta:
        model = Booking
        fields = [
            "bookingId",
            "pickupAddress",
            "dropAddress",
            "otp",
            "fare",
            "bookingStatus",
        ]


class BookingDetailsSerializer(serializers.ModelSerializer):
    bookingId = serializers.IntegerField(source="booking_id")
    customerId = serializers.IntegerField(source="customer_id")
    riderId = serializers.IntegerField(source="rider_id")
    pickupLatitude = serializers.FloatField(source="pickup_latitude")
    pickupLongitude = serializers.FloatField(source="pickup_longitude")
    pickupAddress = serializers.CharField(source="pickup_address")
    dropLatitude = serializers.FloatField(source="drop_latitude")
    dropLongitude = serializers.FloatField(source="drop_longitude")
    dropAddress = serializers.CharField(source="drop_address")
    estimatedTime = serializers.FloatField(source="estimated_time")
    bookingStatus = serializers.CharField(source="booking_status")
    createdAt = serializers.DateTimeField(source="created_at")
    acceptedAt = serializers.DateTimeField(source="accepted_at", allow_null=True)
    startedAt = serializers.DateTimeField(source="started_at", allow_null=True)
    completedAt = serializers.DateTimeField(source="completed_at", allow_null=True)
    cancelledAt = serializers.DateTimeField(source="cancelled_at", allow_null=True)

    class Meta:
        model = Booking
        fields = [
            "bookingId",
            "customerId",
            "riderId",
            "pickupLatitude",
            "pickupLongitude",
            "pickupAddress",
            "dropLatitude",
            "dropLongitude",
            "dropAddress",
            "distance",
            "estimatedTime",
            "fare",
            "otp",
            "bookingStatus",
            "createdAt",
            "acceptedAt",
            "startedAt",
            "completedAt",
            "cancelledAt",
        ]
