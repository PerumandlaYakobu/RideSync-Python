"Validates rider and vehicle registration data and formats rider profiles for responses."

import re
from rest_framework import serializers
from riders.models import Rider, Vehicle


class VehicleDtoSerializer(serializers.Serializer):
    vehicleNumber = serializers.CharField(
        min_length=5,
        max_length=20,
        allow_blank=False,
        trim_whitespace=True,
        error_messages={
            "blank": "Vehicle number is required",
            "required": "Vehicle number is required",
            "min_length": "Vehicle number must be between 5 and 20 characters",
            "max_length": "Vehicle number must be between 5 and 20 characters",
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
    vehicleCapacity = serializers.IntegerField(
        min_value=1,
        error_messages={
            "required": "Vehicle capacity must be at least 1",
            "min_value": "Vehicle capacity must be at least 1",
        },
    )
    brand = serializers.CharField(
        max_length=50,
        allow_blank=False,
        trim_whitespace=True,
        error_messages={
            "blank": "Vehicle brand is required",
            "required": "Vehicle brand is required",
            "max_length": "Vehicle brand must not exceed 50 characters",
        },
    )
    model = serializers.CharField(
        max_length=50,
        allow_blank=False,
        trim_whitespace=True,
        error_messages={
            "blank": "Vehicle model is required",
            "required": "Vehicle model is required",
            "max_length": "Vehicle model must not exceed 50 characters",
        },
    )
    color = serializers.CharField(
        max_length=30,
        allow_blank=False,
        trim_whitespace=True,
        error_messages={
            "blank": "Vehicle color is required",
            "required": "Vehicle color is required",
            "max_length": "Vehicle color must not exceed 30 characters",
        },
    )

    def validate_vehicleType(self, value: str) -> str:
        if not re.fullmatch(r"(?i)(BIKE|AUTO|CAR)", value.strip()):
            raise serializers.ValidationError("Vehicle type must be BIKE, AUTO or CAR")
        return value.strip().upper()


class RiderDtoSerializer(serializers.Serializer):
    name = serializers.CharField(
        min_length=2,
        max_length=50,
        allow_blank=False,
        trim_whitespace=True,
        error_messages={
            "blank": "Name is required",
            "required": "Name is required",
            "min_length": "Name must be between 2 and 50 characters",
            "max_length": "Name must be between 2 and 50 characters",
        },
    )
    phone = serializers.IntegerField(
        min_value=6000000000,
        max_value=9999999999,
        error_messages={
            "required": "Phone number must be a valid 10 digit number",
            "min_value": "Phone number must be a valid 10 digit number",
            "max_value": "Phone number must be a valid 10 digit number",
        },
    )
    email = serializers.EmailField(
        allow_blank=False,
        error_messages={
            "blank": "Email is required",
            "required": "Email is required",
            "invalid": "Enter a valid email address",
        },
    )
    drivingLicenseNumber = serializers.CharField(
        min_length=5,
        max_length=30,
        allow_blank=False,
        trim_whitespace=True,
        error_messages={
            "blank": "Driving license number is required",
            "required": "Driving license number is required",
            "min_length": "Driving license number must be between 5 and 30 characters",
            "max_length": "Driving license number must be between 5 and 30 characters",
        },
    )
    vehicle = VehicleDtoSerializer(
        required=True,
        allow_null=False,
        error_messages={
            "required": "Vehicle details are required",
            "null": "Vehicle details are required",
        },
    )


class VehicleOutputSerializer(serializers.ModelSerializer):
    vehicleId = serializers.IntegerField(source="vehicle_id")
    vehicleNumber = serializers.CharField(source="vehicle_number")
    vehicleType = serializers.CharField(source="vehicle_type")
    vehicleCapacity = serializers.IntegerField(source="vehicle_capacity")

    class Meta:
        model = Vehicle
        fields = [
            "vehicleId",
            "vehicleNumber",
            "vehicleType",
            "brand",
            "model",
            "color",
            "vehicleCapacity",
        ]


class RiderOutputSerializer(serializers.ModelSerializer):
    riderId = serializers.IntegerField(source="rider_id")
    walletBalance = serializers.FloatField(source="wallet_balance")
    drivingLicenseNumber = serializers.CharField(source="driving_license_number")
    averageRating = serializers.FloatField(source="average_rating")
    createdAt = serializers.DateTimeField(source="created_at")
    updatedAt = serializers.DateTimeField(source="updated_at", allow_null=True)
    vehicle = VehicleOutputSerializer()

    class Meta:
        model = Rider
        fields = [
            "riderId",
            "name",
            "phone",
            "email",
            "walletBalance",
            "drivingLicenseNumber",
            "status",
            "averageRating",
            "createdAt",
            "updatedAt",
            "vehicle",
        ]
