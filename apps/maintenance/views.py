from django.contrib import messages
from django.utils.translation import gettext as _
from django.utils.translation import ngettext
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.decorators import office_manager_required
from apps.core import clock
from apps.desks.models import Desk

from .exceptions import MaintenanceError
from .forms import CleaningDayForm, FaultReportForm
from .models import FaultReport
from .selectors import used_desks
from .services import (
    order_repair,
    report_fault,
    resolve_fault,
    take_desk_out_of_order,
)


@login_required
def report(request, code):
    desk = get_object_or_404(Desk, code=code)
    form = FaultReportForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        report_fault(request.user, desk, form.cleaned_data["description"])
        messages.success(
            request,
            _("Dziękujemy, usterka stanowiska %(desk)s została zgłoszona.")
            % {"desk": desk.code},
        )
        return redirect(desk)
    return render(request, "maintenance/report.html", {"desk": desk, "form": form})


@office_manager_required
def fault_list(request):
    """Otwarte zgłoszenia, najstarsze na górze – to je trzeba zlecić najpierw."""
    reports = (
        FaultReport.objects.filter(status__in=FaultReport.OPEN_STATUSES)
        .select_related("desk", "reported_by")
        .order_by("reported_at")
    )
    return render(request, "maintenance/fault_list.html", {"reports": reports})


@office_manager_required
@require_POST
def order(request, pk):
    report = get_object_or_404(FaultReport, pk=pk)
    try:
        order_repair(report)
    except MaintenanceError as error:
        messages.error(request, str(error))
    else:
        messages.success(
            request, _("Zlecono naprawę stanowiska %(desk)s.") % {"desk": report.desk.code}
        )
    return redirect("maintenance:list")


@office_manager_required
@require_POST
def disable_desk(request, pk):
    report = get_object_or_404(FaultReport.objects.select_related("desk"), pk=pk)
    cancelled = take_desk_out_of_order(report.desk)
    messages.success(
        request,
        ngettext(
            "Stanowisko %(desk)s wyłączone z rezerwacji. Anulowano %(count)d rezerwację.",
            "Stanowisko %(desk)s wyłączone z rezerwacji. Anulowano %(count)d rezerwacji.",
            len(cancelled),
        )
        % {"desk": report.desk.code, "count": len(cancelled)},
    )
    return redirect("maintenance:list")


@office_manager_required
@require_POST
def resolve(request, pk):
    report = get_object_or_404(FaultReport.objects.select_related("desk"), pk=pk)
    try:
        resolve_fault(report)
    except MaintenanceError as error:
        messages.error(request, str(error))
    else:
        messages.success(
            request, _("Usterka stanowiska %(desk)s usunięta.") % {"desk": report.desk.code}
        )
    return redirect("maintenance:list")


@office_manager_required
def cleaning_list(request):
    """Lista dla ekipy sprzątającej: tylko faktycznie używane stanowiska."""
    form = CleaningDayForm(request.GET or None, initial={"date": clock.today()})
    day = form.cleaned_data["date"] if form.is_valid() else clock.today()
    return render(
        request,
        "maintenance/cleaning_list.html",
        {"form": form, "day": day, "desks": used_desks(day)},
    )
