from django.urls import path

from . import views

app_name = "reservations"

urlpatterns = [
    path("", views.my_reservations, name="mine"),
    path("new/", views.new_reservation, name="new"),
    path("map/", views.office_map, name="map"),
    path("create/", views.create, name="create"),
    path("<int:pk>/swap/", views.swap, name="swap"),
    path("<int:pk>/cancel/", views.cancel, name="cancel"),
    path("<int:pk>/check-out/", views.check_out_view, name="check_out"),
    path("cancel/<str:token>/", views.cancel_by_token, name="cancel_by_token"),
    path("check-in/<uuid:token>/", views.check_in_view, name="check_in"),
    path(
        "check-in/<uuid:token>/move/",
        views.move_and_check_in_view,
        name="move_and_check_in",
    ),
]
