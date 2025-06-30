from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render

from apps.accounts.decorators import office_manager_required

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


@login_required
def desk_scan(request, token):
    """Adres zakodowany w naklejce QR. Na razie prowadzi do stanowiska."""
    desk = get_object_or_404(Desk, qr_token=token)
    return redirect(desk)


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

    page = Paginator(desks, settings.QR_PRINT_PAGE_SIZE).get_page(
        request.GET.get("page")
    )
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
            "page": page,
            "zones": Zone.objects.all(),
            "selected_zone": selected_zone,
        },
    )
