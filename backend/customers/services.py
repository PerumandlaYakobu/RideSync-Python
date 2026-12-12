"Customer operations: create, retrieve, and remove customer records."

from django.utils import timezone

from core.exceptions import ApiDomainError
from customers.models import Customer
from customers.serializers import CustomerSerializer


def register_customer(validated_data: dict) -> dict:
    """Create a customer if email and phone are unique."""
    email = validated_data["email"]
    phone = validated_data["phone"]

    if Customer.objects.filter(email=email).exists() or Customer.objects.filter(phone=phone).exists():
        raise ApiDomainError(208, "customer already exist", "null")

    customer = Customer.objects.create(
        name=validated_data["name"],
        phone=phone,
        email=email,
        wallet=0.0,
        created_at=timezone.now(),
        updated_at=None,
    )
    return CustomerSerializer(customer).data


def get_customer_by_id(customer_id: int) -> dict:
    """Return serialized customer or raise 404 domain error."""
    customer = Customer.objects.filter(id=customer_id).first()
    if customer is None:
        raise ApiDomainError(404, "customer not found", "Not Found")
    return CustomerSerializer(customer).data


def delete_customer_by_id(customer_id: int) -> None:
    """Delete a customer by ID or raise 404 domain error."""
    customer = Customer.objects.filter(id=customer_id).first()
    if customer is None:
        raise ApiDomainError(404, "customer not found", "Not Found")
    customer.delete()
