"Customer API boundary: validates requests, calls customer services, and wraps results in standard responses."

from rest_framework.decorators import api_view

from core.params import parse_int_param
from core.responses import api_response
from customers.serializers import CustomerRegistrationSerializer
from customers.services import delete_customer_by_id, get_customer_by_id, register_customer


@api_view(["POST"])
def customer_register(request):
    serializer = CustomerRegistrationSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = register_customer(serializer.validated_data)
    return api_response(201, "Customer register successfull", data)


@api_view(["GET"])
def get_customer(request):
    customer_id = parse_int_param(request, "id")
    data = get_customer_by_id(customer_id)
    return api_response(201, "person found", data)


@api_view(["DELETE"])
def delete_customer(request):
    customer_id = parse_int_param(request, "id")
    delete_customer_by_id(customer_id)
    return api_response(201, "customer deleted sucessfully", None)
