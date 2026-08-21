"""Rezerwacje osoby, której konto zostało wyłączone."""

from django.db import transaction

from apps.core import clock

from ..models import Reservation, ReservationEvent
from .events import record_events


def cancel_for_deactivated_user(user):
    """Zwalnia aktywne rezerwacje od dziś, żeby stanowiska nie stały puste.

    Status „anulowana w terminie” – nie liczy się do niewykorzystanych (KPI-1).
    Zwraca liczbę anulowanych rezerwacji.
    """
    now = clock.now()
    with transaction.atomic():
        ids = list(
            Reservation.objects.select_for_update()
            .filter(
                user=user,
                date__gte=clock.localtime(now).date(),
                status=Reservation.Status.ACTIVE,
            )
            .values_list("pk", flat=True)
        )
        Reservation.objects.filter(pk__in=ids).update(
            status=Reservation.Status.CANCELLED_ON_TIME
        )
        record_events(
            ids,
            ReservationEvent.Reason.ACCOUNT_DEACTIVATED,
            from_status=Reservation.Status.ACTIVE,
            to_status=Reservation.Status.CANCELLED_ON_TIME,
            at=now,
        )
    return len(ids)
