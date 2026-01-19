import datetime

from django.shortcuts import render

from apps.accounts.decorators import office_manager_required
from apps.core import clock

from .forms import PeriodForm
from .kpi import build_report

DEFAULT_PERIOD_DAYS = 30


def _default_period():
    end = clock.today() - datetime.timedelta(days=1)
    return {"start": end - datetime.timedelta(days=DEFAULT_PERIOD_DAYS - 1), "end": end}


@office_manager_required
def kpi(request):
    form = PeriodForm(request.GET if "start" in request.GET else None, initial=_default_period())
    period = form.cleaned_data if form.is_valid() else _default_period()
    report = build_report(period["start"], period["end"])
    return render(request, "reports/kpi.html", {"form": form, "report": report})
