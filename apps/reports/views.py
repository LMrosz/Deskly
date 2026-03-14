import datetime

from django.conf import settings
from django.shortcuts import render

from apps.accounts.decorators import office_manager_required
from apps.core import clock
from apps.maintenance.kpi import reservations_on_operational_desks, repairs_ordered_on_time
from apps.teams.kpi import team_days_with_quorum

from .forms import PeriodForm
from .kpi import build_report, working_days

DEFAULT_PERIOD_DAYS = 30


def _default_period():
    end = clock.today() - datetime.timedelta(days=1)
    return {"start": end - datetime.timedelta(days=DEFAULT_PERIOD_DAYS - 1), "end": end}


def period_from_request(request):
    """Okres z parametrów GET albo domyślnie ostatnie 30 zamkniętych dni."""
    form = PeriodForm(
        request.GET if "start" in request.GET else None, initial=_default_period()
    )
    period = form.cleaned_data if form.is_valid() else _default_period()
    return form, period["start"], period["end"]


@office_manager_required
def kpi(request):
    form, start, end = period_from_request(request)
    report = build_report(start, end)
    targets = {
        "unused": settings.KPI_UNUSED_TARGET_PERCENT,
        "recovered": settings.KPI_RECOVERED_TARGET_PERCENT,
        "operational": settings.KPI_OPERATIONAL_DESK_TARGET_PERCENT,
        "team_presence": settings.KPI_TEAM_PRESENCE_THRESHOLD_PERCENT,
        "team_days": settings.KPI_TEAM_DAYS_TARGET_PERCENT,
    }
    office = {
        "repairs_on_time": repairs_ordered_on_time(report.start, report.end),
        "operational": reservations_on_operational_desks(
            working_days(report.start, report.end)
        ),
    }
    return render(
        request,
        "reports/kpi.html",
        {
            "form": form,
            "report": report,
            "targets": targets,
            "office": office,
            "team_days": team_days_with_quorum(report.start, report.end),
        },
    )
