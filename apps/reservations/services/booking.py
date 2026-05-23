"""Tworzenie i zmiana rezerwacji (WF-01)."""

import datetime

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils.translation import ngettext

from apps.core import clock

from ..exceptions import (
    ConfirmationDeadlinePassed,
    DateInPast,
    DateOutsideHorizon,
    DeskAlreadyTaken,
    DeskOutOfOrder,
    InvalidArrivalTime,
    ReservationNotChangeable,
    UserAlreadyHasReservation,
)
from ..models import Reservation, ReservationEvent
from ..rules import is_valid_arrival_time
from .events import record_event


def create_reservation(user, desk, date, arrival_time):
    _check_horizon(date)
    if not is_valid_arrival_time(arrival_time):
        raise InvalidArrivalTime
    if not desk.is_operational:
        raise DeskOutOfOrder

    reservation = Reservation(user=user, desk=desk, date=date, arrival_time=arrival_time)
    reservation.confirmation_deadline = reservation.default_confirmation_deadline()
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
            record_event(reservation, ReservationEvent.Reason.CREATED, from_status="")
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
        days = settings.BOOKING_HORIZON_DAYS
        raise DateOutsideHorizon(
            ngettext(
                "Rezerwacje są możliwe najwyżej %(days)d dzień naprzód.",
                "Rezerwacje są możliwe najwyżej %(days)d dni naprzód.",
                days,
            )
            % {"days": days}
        )


def _holding_reservation(**filters):
    return (
        Reservation.objects.filter(status__in=Reservation.HOLDING_STATUSES, **filters)
        .select_related("desk")
        .first()
    )


def swap_desk(reservation, new_desk):
    """Przenosi aktywną rezerwację na inne wolne stanowisko w tym samym dniu."""
    if reservation.status != Reservation.Status.ACTIVE:
        raise ReservationNotChangeable
    if not new_desk.is_operational:
        raise DeskOutOfOrder
    if _holding_reservation(desk=new_desk, date=reservation.date) is not None:
        raise DeskAlreadyTaken

    reservation.desk = new_desk
    try:
        with transaction.atomic():
            reservation.save(update_fields=["desk"])
            record_event(
                reservation,
                ReservationEvent.Reason.DESK_SWAPPED,
                from_status=reservation.status,
            )
    except IntegrityError:
        raise DeskAlreadyTaken
    return reservation
