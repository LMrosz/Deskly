from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from apps.accounts.decorators import office_manager_required

from .forms import LayoutForm
from .layout import CELL, build_plan, plan_zone
from .models import Desk, Zone
from .qr import make_qr_svg


def filter_by_zone(desks, zone_id):
    """Zawęża stanowiska do strefy; niepoprawny identyfikator jest ignorowany."""
    if zone_id.isdigit():
        return desks.filter(zone_id=int(zone_id))
    return desks


@login_required
def desk_list(request):
    selected_zone = request.GET.get("zone", "")
    desks = filter_by_zone(Desk.objects.select_related("zone"), selected_zone)

    paginator = Paginator(desks, settings.DESKS_PAGE_SIZE)
    page = paginator.get_page(request.GET.get("page"))
    return render(
        request,
        "desks/desk_list.html",
        {
            "desks": page,
            "page": page,
            "zones": Zone.objects.all(),
            "selected_zone": selected_zone,
        },
    )


@login_required
def desk_detail(request, code):
    desk = get_object_or_404(Desk.objects.select_related("zone"), code=code)
    return render(request, "desks/desk_detail.html", {"desk": desk})



@office_manager_required
def desk_qr(request, code):
    desk = get_object_or_404(Desk, code=code)
    scan_url = request.build_absolute_uri(desk.get_scan_url())
    return render(
        request,
        "desks/desk_qr.html",
        {"desk": desk, "scan_url": scan_url, "qr_svg": make_qr_svg(scan_url)},
    )


@office_manager_required
def desk_qr_sheet(request):
    """Arkusz kodów QR do wydruku, stronicowany i filtrowany po strefie."""
    selected_zone = request.GET.get("zone", "")
    desks = filter_by_zone(Desk.objects.select_related("zone"), selected_zone)
    # „Wszystkie” – jeden wydruk całej strefy zamiast drukowania strona po stronie.
    show_all = request.GET.get("all") == "1"
    size = settings.QR_PRINT_MAX if show_all else settings.QR_PRINT_PAGE_SIZE
    page = Paginator(desks, size).get_page(request.GET.get("page"))
    labels = [
        {
            "desk": desk,
            "qr_svg": make_qr_svg(request.build_absolute_uri(desk.get_scan_url())),
        }
        for desk in page
    ]
    return render(
        request,
        "desks/desk_qr_sheet.html",
        {
            "labels": labels,
            "zone_name": Zone.objects.filter(pk=selected_zone).values_list("name", flat=True).first()
            if selected_zone.isdigit()
            else None,
            "show_all": show_all,
            "page": page,
            "zones": Zone.objects.all(),
            "selected_zone": selected_zone,
        },
    )


# Wolne kratki wokół planu w edytorze – jest gdzie przesunąć stanowisko.
EDITOR_MARGIN = 2


@office_manager_required
def layout_editor(request):
    """Zarządca biura ustawia stanowiska strefy na planie."""
    selected_zone, zone_choices, desks = plan_zone(request.GET.get("zone", ""))
    here = f"{reverse('desks:layout')}?zone={selected_zone}"
    if request.method == "POST" and "reset" in request.POST:
        desks.update(map_x=None, map_y=None, map_rotation=0)
        messages.success(request, _("Stanowiska strefy ułożono od nowa automatycznie."))
        return redirect(here)

    plan = build_plan(desks)
    form = LayoutForm(plan.placements, request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, _("Zapisano układ stanowisk."))
        return redirect(here)
    return render(
        request,
        "desks/layout_editor.html",
        {
            "plan": plan,
            "form": form,
            "zone_choices": zone_choices,
            "selected_zone": selected_zone,
            "cell": CELL,
            "canvas_width": (plan.columns + EDITOR_MARGIN) * CELL,
            "canvas_height": (plan.rows + EDITOR_MARGIN) * CELL,
        },
    )


@office_manager_required
@require_POST
def desk_qr_regenerate(request, code):
    """Nowy kod QR – stary (np. skopiowany albo zgubiony) przestaje działać."""
    desk = get_object_or_404(Desk, code=code)
    desk.regenerate_qr_token()
    messages.success(
        request,
        _("Nowy kod QR stanowiska %(desk)s gotowy – stary już nie działa. Wydrukuj i naklej nowy.")
        % {"desk": desk.code},
    )
    return redirect("desks:qr", code=desk.code)
