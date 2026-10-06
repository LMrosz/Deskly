from django.contrib import admin
from django.urls import include, path

from apps.core import views as core_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("i18n/setlang/", core_views.set_language, name="set_language"),
    path("accounts/", include("apps.accounts.urls")),
    path("desks/", include("apps.desks.urls")),
    path("reservations/", include("apps.reservations.urls")),
    path("reports/", include("apps.reports.urls")),
    path("maintenance/", include("apps.maintenance.urls")),
    path("teams/", include("apps.teams.urls")),
    path("insights/", include("apps.insights.urls")),
    path("", include("apps.core.urls")),
]
