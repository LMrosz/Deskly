"""Anulowanie rezerwacji przez pracownika (WF-04, RB-06)."""

from django.db import transaction

from apps.core import clock

from ..exceptions import CancellationTooLate, ReservationNotCancellable
from ..models import Reservation, ReservationEvent
from .events import record_event


def cancel_reservation(reservation):
    """Anuluje aktywną rezerwację do terminu potwierdzenia.

    Przed godziną przyjścia: „anulowana w terminie” (nie liczy się do KPI-1).
    Po godzinie przyjścia: „anulowana po terminie” (liczy się jako niewykorzystana).
    """
    now = clock.now()
    with transaction.atomic():
        reservation = Reservation.objects.select_for_update().get(pk=reservation.pk)
        if reservation.status != Reservation.Status.ACTIVE:
            raise ReservationNotCancellable
        if now >= reservation.confirmation_deadline:
            raise CancellationTooLate

        if now < reservation.arrival_at:
            reservation.status = Reservation.Status.CANCELLED_ON_TIME
        else:
            reservation.status = Reservation.Status.CANCELLED_LATE
        reservation.save(update_fields=["status"])
        record_event(
            reservation,
            ReservationEvent.Reason.CANCELLED_BY_USER,
            from_status=Reservation.Status.ACTIVE,
            at=now,
        )
    return reservation
