from django.urls import path

from . import views

app_name = "reports"

urlpatterns = [
    path("kpi/", views.kpi, name="kpi"),
]
