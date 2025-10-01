from django.urls import path

from . import views

app_name = "reservations"

urlpatterns = [
    path("", views.my_reservations, name="mine"),
    path("new/", views.new_reservation, name="new"),
    path("create/", views.create, name="create"),
]
