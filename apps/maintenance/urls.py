from django.urls import path

from . import views

app_name = "maintenance"

urlpatterns = [
    path("report/<str:code>/", views.report, name="report"),
]
