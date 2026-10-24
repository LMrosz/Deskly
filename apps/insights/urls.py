from django.urls import path

from . import views

app_name = "insights"

urlpatterns = [
    path("faults/", views.fault_forecast, name="faults"),
    path("faults/retrain/", views.retrain_fault_model, name="faults_retrain"),
    path("segments/", views.segments, name="segments"),
    path("me/", views.my_profile, name="me"),
    path("me/object/", views.object_to_profiling, name="object"),
    path("me/withdraw/", views.withdraw_objection, name="withdraw_objection"),
]
