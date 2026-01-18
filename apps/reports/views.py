import datetime

from django.shortcuts import render

from apps.accounts.decorators import office_manager_required
from apps.core import clock

from .kpi import build_report

DEFAULT_PERIOD_DAYS = 30


@office_manager_required
def kpi(request):
    end = clock.today() - datetime.timedelta(days=1)
    start = end - datetime.timedelta(days=DEFAULT_PERIOD_DAYS - 1)
    return render(request, "reports/kpi.html", {"report": build_report(start, end)})
