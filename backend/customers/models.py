"Database record for a customer who can request rides."

from django.db import models
from django.utils import timezone


class Customer(models.Model):
    """Customer profile persisted in SQLite (mirrors JPA Customer entity)."""

    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=50)
    phone = models.BigIntegerField(unique=True)
    email = models.EmailField(unique=True)
    wallet = models.FloatField(default=0.0)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "customer"

    def __str__(self) -> str:
        return f"Customer({self.id}, {self.name})"
