"Maps booking lifecycle API paths to their request handlers."

from django.urls import path
from bookings import views

urlpatterns = [
    path("booking/continue-Booking", views.continue_booking_view, name="booking-continue"),
    path("booking/accept", views.accept_booking_view, name="booking-accept"),
    path("booking/rider-arrived", views.rider_arrived_view, name="booking-rider-arrived"),
    path("booking/verify-otp", views.verify_otp_view, name="booking-verify-otp"),
    path("booking/start", views.start_ride_view, name="booking-start"),
    path("booking/complete", views.complete_ride_view, name="booking-complete"),
    path("booking/cancel", views.cancel_ride_view, name="booking-cancel"),
    path("booking/details", views.booking_details_view, name="booking-details"),
]
