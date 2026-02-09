from django.urls import path

from . import views

app_name = "maintenance"

urlpatterns = [
    path("", views.fault_list, name="list"),
    path("report/<str:code>/", views.report, name="report"),
    path("<int:pk>/order/", views.order, name="order"),
    path("<int:pk>/disable-desk/", views.disable_desk, name="disable_desk"),
    path("<int:pk>/resolve/", views.resolve, name="resolve"),
]
