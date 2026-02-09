"""Anulowanie rezerwacji przez system z powodu usterki stanowiska."""

from django.db import transaction

from apps.core import clock

from ..models import Reservation, ReservationEvent
from .events import record_events


def cancel_for_desk_fault(desk):
    """Anuluje aktywne rezerwacje stanowiska od dziś. Nie liczą się do KPI-1.

    Potwierdzone dzisiejsze rezerwacje zostają – pracownik już przy biurku siedzi.
    Zwraca anulowane rezerwacje (np. do powiadomień).
    """
    now = clock.now()
    with transaction.atomic():
        ids = list(
            Reservation.objects.select_for_update()
            .filter(
                desk=desk,
                date__gte=clock.localtime(now).date(),
                status=Reservation.Status.ACTIVE,
            )
            .values_list("pk", flat=True)
        )
        Reservation.objects.filter(pk__in=ids).update(
            status=Reservation.Status.CANCELLED_DESK_FAULT
        )
        record_events(
            ids,
            ReservationEvent.Reason.DESK_FAULT,
            from_status=Reservation.Status.ACTIVE,
            to_status=Reservation.Status.CANCELLED_DESK_FAULT,
            at=now,
        )
    return list(Reservation.objects.filter(pk__in=ids).select_related("user", "desk"))
