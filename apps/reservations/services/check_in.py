"""Potwierdzanie obecności przez skan kodu QR stanowiska (WF-02, RB-04)."""

from django.db import transaction

from apps.core import clock

from ..exceptions import NoReservationToday
from ..models import Reservation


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
            raise NoReservationToday

        reservation.status = Reservation.Status.CONFIRMED
        reservation.checked_in_at = now
        reservation.save(update_fields=["status", "checked_in_at"])
    return reservation
