from django.contrib import messages
from django.utils.translation import gettext as _
from django.utils.translation import ngettext
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from apps.accounts.decorators import office_manager_required
from apps.core import clock
from apps.desks.models import Desk

from .exceptions import MaintenanceError
from .forms import CleaningDayForm, FaultReportForm
from .models import FaultReport
from .selectors import used_desks
from .services import (
    open_reports_count,
    order_repair,
    return_desk_to_service,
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
    disabled = Desk.objects.filter(status=Desk.Status.OUT_OF_ORDER).select_related("zone").order_by("code")
    return render(
        request, "maintenance/fault_list.html", {"reports": reports, "disabled_desks": disabled}
    )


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
            request,
            _("Naprawa stanowiska %(desk)s oznaczona jako zlecona.") % {"desk": report.desk.code},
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
        desk = Desk.objects.get(pk=report.desk_id)
        still_open = open_reports_count(desk.pk)
        if desk.is_operational:
            text = _("Usterka stanowiska %(desk)s usunięta – stanowisko można rezerwować.")
        else:
            text = ngettext(
                "Usterka stanowiska %(desk)s usunięta. Stanowisko nadal wyłączone – zostało %(count)d otwarte zgłoszenie.",
                "Usterka stanowiska %(desk)s usunięta. Stanowisko nadal wyłączone – zostały %(count)d otwarte zgłoszenia.",
                still_open,
            )
        messages.success(request, text % {"desk": desk.code, "count": still_open})
    return redirect("maintenance:list")


@office_manager_required
@require_POST
def enable_desk(request, code):
    """Zarządca przywraca stanowisko do rezerwacji, np. po pomyłce albo gdy usterka nie przeszkadza."""
    desk = get_object_or_404(Desk, code=code)
    return_desk_to_service(desk)
    messages.success(request, _("Stanowisko %(desk)s znów można rezerwować.") % {"desk": desk.code})
    target = request.POST.get("next", "")
    if url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()}):
        return redirect(target)
    return redirect("maintenance:list")


@office_manager_required
def cleaning_list(request):
    """Lista dla ekipy sprzątającej: tylko faktycznie używane stanowiska."""
    # Formularz wiązany tylko, gdy podano dzień – obce parametry nie dają błędu.
    form = CleaningDayForm(request.GET if "date" in request.GET else None, initial={"date": clock.today()})
    day = form.cleaned_data["date"] if form.is_valid() else clock.today()
    return render(
        request,
        "maintenance/cleaning_list.html",
        {"form": form, "day": day, "desks": used_desks(day)},
    )
