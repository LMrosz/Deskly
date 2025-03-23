from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .models import Desk


@login_required
def desk_list(request):
    desks = Desk.objects.all()
    return render(request, "desks/desk_list.html", {"desks": desks})
