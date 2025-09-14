"""Operacje zmieniające rezerwacje. Widoki wołają tylko te funkcje."""

import datetime

from django.conf import settings
from django.db import IntegrityError, transaction

from apps.core import clock

from .exceptions import (
    ConfirmationDeadlinePassed,
    DateInPast,
    DateOutsideHorizon,
    DeskAlreadyTaken,
    DeskOutOfOrder,
    InvalidArrivalTime,
    UserAlreadyHasReservation,
)
from .models import Reservation
from .rules import is_valid_arrival_time


def create_reservation(user, desk, date, arrival_time):
    _check_horizon(date)
    if not is_valid_arrival_time(arrival_time):
        raise InvalidArrivalTime
    if not desk.is_operational:
        raise DeskOutOfOrder

    reservation = Reservation(user=user, desk=desk, date=date, arrival_time=arrival_time)
    if reservation.confirmation_deadline <= clock.now():
        raise ConfirmationDeadlinePassed

    existing = _holding_reservation(user=user, date=date)
    if existing is not None:
        raise UserAlreadyHasReservation(existing)
    if _holding_reservation(desk=desk, date=date) is not None:
        raise DeskAlreadyTaken

    try:
        with transaction.atomic():
            reservation.save()
    except IntegrityError:
        # Ktoś zdążył między sprawdzeniem a zapisem (dwa kliknięcia w tej samej
        # chwili). Rozstrzyga ograniczenie unikalności w bazie.
        existing = _holding_reservation(user=user, date=date)
        if existing is not None:
            raise UserAlreadyHasReservation(existing)
        raise DeskAlreadyTaken
    return reservation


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


def _holding_reservation(**filters):
    return (
        Reservation.objects.filter(status__in=Reservation.HOLDING_STATUSES, **filters)
        .select_related("desk")
        .first()
    )
