"Allowed booking lifecycle states and supported vehicle categories."

from django.db import models


class BookingStatus(models.TextChoices):
    CREATED = "CREATED", "Created"
    SEARCHING = "SEARCHING", "Searching"
    RIDER_ASSIGNED = "RIDER_ASSIGNED", "Rider Assigned"
    RIDER_ACCEPTED = "RIDER_ACCEPTED", "Rider Accepted"
    RIDER_REJECTED = "RIDER_REJECTED", "Rider Rejected"
    RIDER_ARRIVED = "RIDER_ARRIVED", "Rider Arrived"
    OTP_VERIFIED = "OTP_VERIFIED", "OTP Verified"
    STARTED = "STARTED", "Started"
    COMPLETED = "COMPLETED", "Completed"
    CANCELLED = "CANCELLED", "Cancelled"


class VehicleType(models.TextChoices):
    AUTO = "AUTO", "Auto"
    BIKE = "BIKE", "Bike"
    CAR = "CAR", "Car"
