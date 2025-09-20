from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from apps.core import clock

from .selectors import upcoming_reservations


@login_required
def my_reservations(request):
    reservations = upcoming_reservations(request.user, clock.today())
    return render(
        request, "reservations/my_reservations.html", {"reservations": reservations}
    )
