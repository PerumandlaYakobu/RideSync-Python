"Rider API boundary: validates incoming requests and delegates rider work to services."

from rest_framework.decorators import api_view
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from core.params import parse_int_param
from core.responses import api_response
from riders.serializers import RiderDtoSerializer
from riders.services import (
    delete_rider_by_id,
    get_ride_requests,
    get_rider_by_id,
    register_rider,
    update_rider_status,
)


@api_view(["POST"])
def register_rider_view(request):
    serializer = RiderDtoSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = register_rider(serializer.validated_data)
    return Response(data, status=200)


@api_view(["POST"])
def get_rider_view(request):
    rider_id = parse_int_param(request, "id")
    data = get_rider_by_id(rider_id)
    return Response(data, status=200)


@api_view(["DELETE"])
def delete_rider_view(request):
    rider_id = parse_int_param(request, "id")
    data = delete_rider_by_id(rider_id)
    return api_response(
        200,
        f"Rider with id {rider_id} deleted successfully",
        data,
        camel_case=True,
    )


@api_view(["GET"])
def get_rider_requests_view(request):
    rider_id = parse_int_param(request, "riderId")
    requests_list = get_ride_requests(rider_id)
    return Response(requests_list, status=200)


@api_view(["PATCH"])
def update_rider_status_view(request):
    rider_id = parse_int_param(request, "riderId")
    status_param = request.query_params.get("status")
    if not status_param or not str(status_param).strip():
        raise ValidationError({"status": "status query parameter is required"})

    updated_status, rider_data = update_rider_status(rider_id, status_param)
    return api_response(
        200,
        f"Rider status updated to {updated_status}",
        rider_data,
        camel_case=True,
    )
