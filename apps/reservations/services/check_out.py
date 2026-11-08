"""Zwolnienie stanowiska po pracy: kto wychodzi wcześniej, oddaje biurko innym."""

from django.db import transaction

from apps.core import clock

from ..exceptions import CheckOutError
from ..models import Reservation, ReservationEvent
from .events import record_event


def check_out(reservation):
    """Kończy dzisiejszą potwierdzoną rezerwację; stanowisko od razu jest wolne.

    Rezerwacja zostaje wykorzystana (był check-in), więc nie wpływa na KPI-1
    ani na ocenę nawyków – zmienia się tylko to, że nie blokuje już biurka.
    """
    now = clock.now()
    with transaction.atomic():
        reservation = Reservation.objects.select_for_update().get(pk=reservation.pk)
        if (
            reservation.status != Reservation.Status.CONFIRMED
            or reservation.date != clock.localtime(now).date()
        ):
            raise CheckOutError
        reservation.status = Reservation.Status.CHECKED_OUT
        reservation.checked_out_at = now
        reservation.save(update_fields=["status", "checked_out_at"])
        record_event(
            reservation,
            ReservationEvent.Reason.CHECK_OUT,
            from_status=Reservation.Status.CONFIRMED,
            at=now,
        )
    return reservation
