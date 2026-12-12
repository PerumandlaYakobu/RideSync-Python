"Database representation of a ride booking and its lifecycle timestamps."

from django.db import models
from django.utils import timezone

from bookings.enums import BookingStatus


class Booking(models.Model):
    """Ride booking lifecycle persisted in SQLite (mirrors JPA Booking entity)."""

    booking_id = models.AutoField(primary_key=True)
    customer_id = models.IntegerField(db_index=True)
    rider_id = models.IntegerField(default=0, db_index=True)
    pickup_latitude = models.FloatField()
    pickup_longitude = models.FloatField()
    pickup_address = models.CharField(max_length=200)
    drop_latitude = models.FloatField()
    drop_longitude = models.FloatField()
    drop_address = models.CharField(max_length=200)
    distance = models.FloatField()
    estimated_time = models.FloatField()
    fare = models.FloatField()
    otp = models.IntegerField()
    booking_status = models.CharField(
        max_length=25,
        choices=BookingStatus.choices,
        default=BookingStatus.CREATED,
        db_index=True,
    )
    created_at = models.DateTimeField(default=timezone.now)
    accepted_at = models.DateTimeField(null=True, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "booking"

    def __str__(self) -> str:
        return f"Booking({self.booking_id}, {self.booking_status}, rider={self.rider_id})"
