from django.urls import path

from . import views

app_name = "insights"

urlpatterns = [
    path("faults/", views.fault_forecast, name="faults"),
    path("faults/retrain/", views.retrain_fault_model, name="faults_retrain"),
]
