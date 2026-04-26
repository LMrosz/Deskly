from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("i18n/", include("django.conf.urls.i18n")),
    path("accounts/", include("apps.accounts.urls")),
    path("desks/", include("apps.desks.urls")),
    path("reservations/", include("apps.reservations.urls")),
    path("reports/", include("apps.reports.urls")),
    path("maintenance/", include("apps.maintenance.urls")),
    path("teams/", include("apps.teams.urls")),
    path("", include("apps.core.urls")),
]
