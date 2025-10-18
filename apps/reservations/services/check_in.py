"""Potwierdzanie obecności przez skan kodu QR stanowiska (WF-02, RB-04)."""

from django.db import transaction

from apps.core import clock

from ..exceptions import (
    AlreadyCheckedIn,
    CheckInTooEarly,
    CheckInTooLate,
    CheckInWrongDay,
    NoReservationToday,
    WrongDeskScanned,
)
from ..models import Reservation
from ..rules import check_in_opens_at


def check_in(user, desk):
    now = clock.now()
    with transaction.atomic():
        reservation = (
            Reservation.objects.select_for_update()
            .filter(
                user=user,
                date=clock.localtime(now).date(),
                status__in=Reservation.HOLDING_STATUSES,
            )
            .first()
        )
        if reservation is None:
            released = Reservation.objects.filter(
                user=user,
                date=clock.localtime(now).date(),
                status=Reservation.Status.RELEASED,
            ).first()
            if released is not None:
                raise CheckInTooLate(released)
            upcoming = (
                Reservation.objects.filter(
                    user=user,
                    date__gt=clock.localtime(now).date(),
                    status__in=Reservation.HOLDING_STATUSES,
                )
                .order_by("date")
                .first()
            )
            if upcoming is not None:
                raise CheckInWrongDay(upcoming)
            raise NoReservationToday
        if reservation.status == Reservation.Status.CONFIRMED:
            raise AlreadyCheckedIn(reservation)

        opens_at = check_in_opens_at(reservation.date)
        if clock.localtime(now).replace(tzinfo=None) < opens_at:
            raise CheckInTooEarly(opens_at)
        # RB-04: najpóźniej w chwili poprzedzającej termin potwierdzenia.
        if now >= reservation.confirmation_deadline:
            raise CheckInTooLate(reservation)
        if reservation.desk_id != desk.pk:
            raise WrongDeskScanned(reservation, desk)

        reservation.status = Reservation.Status.CONFIRMED
        reservation.checked_in_at = now
        reservation.save(update_fields=["status", "checked_in_at"])
    return reservation
