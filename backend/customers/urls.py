"Maps customer API paths to their request handlers."

from django.urls import path
from customers import views

urlpatterns = [
    path("customer/customerregister", views.customer_register, name="customer-register"),
    path("customer/getcustomer", views.get_customer, name="customer-get"),
    path("customer/deletecustomer", views.delete_customer, name="customer-delete"),
]
