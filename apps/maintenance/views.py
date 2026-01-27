from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from apps.accounts.decorators import office_manager_required
from apps.desks.models import Desk

from .forms import FaultReportForm
from .models import FaultReport
from .services import report_fault


@login_required
def report(request, code):
    desk = get_object_or_404(Desk, code=code)
    form = FaultReportForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        report_fault(request.user, desk, form.cleaned_data["description"])
        messages.success(
            request, f"Dziękujemy, usterka stanowiska {desk.code} została zgłoszona."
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
