from django.urls import path

from . import views

app_name = "teams"

urlpatterns = [
    path("", views.overview, name="overview"),
    path("<int:pk>/days/new/", views.plan_day, name="plan_day"),
    path("days/<int:pk>/", views.day_detail, name="day"),
    path("days/<int:pk>/cancel/", views.cancel_day, name="cancel_day"),
]
