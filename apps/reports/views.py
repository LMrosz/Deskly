import csv
import datetime

from django.conf import settings
from django.http import HttpResponse
from django.shortcuts import render
from django.utils.translation import gettext as _

from apps.accounts.decorators import statistics_required
from apps.core import clock
from apps.maintenance.kpi import reservations_on_operational_desks, repairs_ordered_on_time
from apps.teams.kpi import team_days_with_quorum

from .forms import PeriodForm
from .kpi import build_report, working_days
from .occupancy import daily_usage, usage_summary, weekday_averages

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


@statistics_required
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


def _usage_for(start, end):
    end = min(end, clock.today() - datetime.timedelta(days=1))
    return start, end, daily_usage(working_days(start, end))


@statistics_required
def statistics(request):
    """Zajętość biura dla zarządu: ile stanowisk faktycznie jest potrzebnych."""
    form, start, end = period_from_request(request)
    start, end, usages = _usage_for(start, end)
    return render(
        request,
        "reports/statistics.html",
        {
            "form": form,
            "start": start,
            "end": end,
            "usages": usages,
            "weekdays": weekday_averages(usages),
            "summary": usage_summary(usages),
        },
    )


@statistics_required
def statistics_csv(request):
    """Dane dzienne do arkusza zarządu (separator ; dla polskiego Excela)."""
    _form, start, end = period_from_request(request)
    start, end, usages = _usage_for(start, end)
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = (
        f'attachment; filename="zajetosc_{start:%Y%m%d}_{end:%Y%m%d}.csv"'
    )
    response.write("﻿")  # BOM, żeby Excel poprawnie odczytał polskie znaki
    writer = csv.writer(response, delimiter=";")
    writer.writerow(
        [_("dzień"), _("stanowiska"), _("zarezerwowane"), _("używane"), _("zajętość %")]
    )
    for usage in usages:
        writer.writerow(
            [
                usage.date.isoformat(),
                usage.desks,
                usage.reserved,
                usage.used,
                "" if usage.used_percent is None else str(usage.used_percent).replace(".", ","),
            ]
        )
    return response
