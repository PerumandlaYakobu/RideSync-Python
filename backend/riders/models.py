"Database records and allowed status values for riders and their vehicles."

from django.db import models
from django.utils import timezone


class VehicleType(models.TextChoices):
    AUTO = "AUTO", "Auto"
    BIKE = "BIKE", "Bike"
    CAR = "CAR", "Car"


class RiderStatus(models.TextChoices):
    OFFLINE = "OFFLINE", "Offline"
    AVAILABLE = "AVAILABLE", "Available"
    BUSY = "BUSY", "Busy"


class Vehicle(models.Model):
    """Rider vehicle details (mirrors JPA Vehicle entity)."""

    vehicle_id = models.AutoField(primary_key=True)
    vehicle_number = models.CharField(max_length=20)
    vehicle_type = models.CharField(max_length=10, choices=VehicleType.choices)
    brand = models.CharField(max_length=50)
    model = models.CharField(max_length=50)
    color = models.CharField(max_length=30)
    vehicle_capacity = models.IntegerField()

    class Meta:
        db_table = "vehicle"

    def __str__(self) -> str:
        return f"Vehicle({self.vehicle_id}, {self.vehicle_type} {self.vehicle_number})"


class Rider(models.Model):
    """Rider profile persisted in SQLite (mirrors JPA Rider entity)."""

    rider_id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=50)
    phone = models.BigIntegerField()
    email = models.EmailField()
    wallet_balance = models.FloatField(default=0.0)
    driving_license_number = models.CharField(max_length=30)
    status = models.CharField(
        max_length=20,
        choices=RiderStatus.choices,
        default=RiderStatus.OFFLINE,
    )
    average_rating = models.FloatField(default=0.0)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(null=True, blank=True)
    vehicle = models.OneToOneField(
        Vehicle,
        on_delete=models.CASCADE,
        related_name="rider",
    )

    class Meta:
        db_table = "rider"

    def delete(self, *args, **kwargs):
        """Mirror JPA CascadeType.ALL by deleting the linked Vehicle too."""
        vehicle = getattr(self, "vehicle", None)
        result = super().delete(*args, **kwargs)
        if vehicle is not None:
            vehicle.delete()
        return result

    def __str__(self) -> str:
        return f"Rider({self.rider_id}, {self.name}, {self.status})"
