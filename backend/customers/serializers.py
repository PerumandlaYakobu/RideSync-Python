"Validates customer input and formats customer records for API responses."

from rest_framework import serializers
from customers.models import Customer


class CustomerRegistrationSerializer(serializers.Serializer):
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


class CustomerSerializer(serializers.ModelSerializer):
    createdAt = serializers.DateTimeField(source="created_at")
    updatedAt = serializers.DateTimeField(source="updated_at", allow_null=True)

    class Meta:
        model = Customer
        fields = ["id", "name", "phone", "email", "wallet", "createdAt", "updatedAt"]
