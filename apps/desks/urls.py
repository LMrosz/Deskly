from django.urls import path

from . import views

app_name = "desks"

urlpatterns = [
    path("", views.desk_list, name="list"),
    path("qr/", views.desk_qr_sheet, name="qr_sheet"),
    path("scan/<uuid:token>/", views.desk_scan, name="scan"),
    path("<str:code>/", views.desk_detail, name="detail"),
    path("<str:code>/qr/", views.desk_qr, name="qr"),
]
