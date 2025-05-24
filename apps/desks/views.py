from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import render

from .models import Desk


@login_required
def desk_list(request):
    desks = Desk.objects.select_related("zone")
    paginator = Paginator(desks, settings.DESKS_PAGE_SIZE)
    page = paginator.get_page(request.GET.get("page"))
    return render(request, "desks/desk_list.html", {"desks": page, "page": page})
