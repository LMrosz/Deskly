from django.urls import path

from apps.reservations import views as reservation_views

from . import views

app_name = "desks"

urlpatterns = [
    path("", views.desk_list, name="list"),
    path("qr/", views.desk_qr_sheet, name="qr_sheet"),
    path("layout/", views.layout_editor, name="layout"),
    # Adres zakodowany w naklejkach QR – nie zmieniać, naklejki są już wydrukowane.
    path("scan/<uuid:token>/", reservation_views.scan, name="scan"),
    path("<str:code>/", views.desk_detail, name="detail"),
    path("<str:code>/qr/", views.desk_qr, name="qr"),
    path("<str:code>/qr/regenerate/", views.desk_qr_regenerate, name="qr_regenerate"),
]
