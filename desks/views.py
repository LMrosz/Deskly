from django.shortcuts import render

from .models import Desk


def desk_list(request):
    desks = Desk.objects.all()
    return render(request, "desks/desk_list.html", {"desks": desks})
