"""Operacje zmieniające rezerwacje. Widoki wołają tylko te funkcje."""

import datetime

from django.conf import settings

from apps.core import clock

from .exceptions import DateInPast, DateOutsideHorizon
from .models import Reservation


def create_reservation(user, desk, date, arrival_time):
    _check_horizon(date)
    return Reservation.objects.create(
        user=user, desk=desk, date=date, arrival_time=arrival_time
    )


def _check_horizon(date):
    """RB-02: od dziś do N-tego dnia kalendarzowego naprzód włącznie."""
    today = clock.today()
    if date < today:
        raise DateInPast
    last_day = today + datetime.timedelta(days=settings.BOOKING_HORIZON_DAYS)
    if date > last_day:
        raise DateOutsideHorizon(
            "Rezerwacje są możliwe najwyżej "
            f"{settings.BOOKING_HORIZON_DAYS} dni naprzód."
        )
