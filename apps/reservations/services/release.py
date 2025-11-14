"""Automatyczne zwalnianie niepotwierdzonych rezerwacji (WF-03, RB-05)."""

from django.db import transaction

from apps.core import clock

from ..models import Reservation


def release_overdue_reservations():
    """Zwalnia aktywne rezerwacje, którym minął termin potwierdzenia.

    Zwraca listę zwolnionych rezerwacji (np. do wysłania powiadomień).
    Wiersze zablokowane przez trwający check-in są pomijane i trafią do
    kolejnego przebiegu – check-in ma pierwszeństwo przed zwolnieniem.
    """
    now = clock.now()
    with transaction.atomic():
        ids = list(
            Reservation.objects.select_for_update(skip_locked=True)
            .filter(
                status=Reservation.Status.ACTIVE,
                confirmation_deadline__lte=now,
            )
            .values_list("pk", flat=True)
        )
        Reservation.objects.filter(pk__in=ids).update(
            status=Reservation.Status.RELEASED
        )
    return list(
        Reservation.objects.filter(pk__in=ids).select_related("user", "desk")
    )
