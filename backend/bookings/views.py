"Booking API boundary: reads request data, invokes lifecycle services, and returns standard responses."

from rest_framework.decorators import api_view

from bookings.serializers import ContinueBookingReqSerializer
from bookings.services import (
    accept_booking,
    cancel_ride,
    complete_ride,
    continue_booking,
    get_booking_details,
    rider_arrived,
    start_ride,
    verify_otp,
)
from core.params import parse_int_param
from core.responses import api_response


@api_view(["POST"])
def continue_booking_view(request):
    customer_id = parse_int_param(request, "customerId")
    serializer = ContinueBookingReqSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = continue_booking(serializer.validated_data, customer_id)
    return api_response(200, "Booking created successfully", data)
    


@api_view(["PATCH"])
def accept_booking_view(request):
    booking_id = parse_int_param(request, "bookingId")
    rider_id = parse_int_param(request, "riderId")
    status_code, message, data = accept_booking(booking_id, rider_id)
    return api_response(status_code, message, data)


@api_view(["PATCH"])
def rider_arrived_view(request):
    booking_id = parse_int_param(request, "bookingId")
    rider_id = parse_int_param(request, "riderId")
    status_code, message, data = rider_arrived(booking_id, rider_id)
    return api_response(status_code, message, data)


@api_view(["PATCH"])
def verify_otp_view(request):
    booking_id = parse_int_param(request, "bookingId")
    rider_id = parse_int_param(request, "riderId")
    otp = parse_int_param(request, "otp")
    status_code, message, data = verify_otp(booking_id, rider_id, otp)
    return api_response(status_code, message, data)


@api_view(["PATCH"])
def start_ride_view(request):
    booking_id = parse_int_param(request, "bookingId")
    rider_id = parse_int_param(request, "riderId")
    status_code, message, data = start_ride(booking_id, rider_id)
    return api_response(status_code, message, data)


@api_view(["PATCH"])
def complete_ride_view(request):
    booking_id = parse_int_param(request, "bookingId")
    rider_id = parse_int_param(request, "riderId")
    status_code, message, data = complete_ride(booking_id, rider_id)
    return api_response(status_code, message, data)


@api_view(["PATCH"])
def cancel_ride_view(request):
    booking_id = parse_int_param(request, "bookingId")
    status_code, message, data = cancel_ride(booking_id)
    return api_response(status_code, message, data)


@api_view(["GET"])
def booking_details_view(request):
    booking_id = parse_int_param(request, "bookingId")
    status_code, message, data = get_booking_details(booking_id)
    return api_response(status_code, message, data)
