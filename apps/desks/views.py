from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render

from .models import Desk, Zone


@login_required
def desk_list(request):
    desks = Desk.objects.select_related("zone")

    selected_zone = request.GET.get("zone", "")
    if selected_zone.isdigit():
        desks = desks.filter(zone_id=int(selected_zone))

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
