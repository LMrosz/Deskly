"""Automatyczne zwalnianie niepotwierdzonych rezerwacji (WF-03, RB-05, RB-09)."""

import datetime

from django.conf import settings
from django.db import transaction

from apps.core import clock
from apps.monitoring.models import ServiceOutage

from ..models import Reservation, ReservationEvent
from .events import record_events

# Jak daleko wstecz szukamy zakończonych awarii przy przesuwaniu terminów.
OUTAGE_LOOKBACK = datetime.timedelta(days=1)


def postpone_deadlines_after_outages():
    """RB-09: niedostępność check-in w ciągu N minut przed terminem przesuwa termin.

    Nowy termin = chwila przywrócenia usługi + N minut. Rezerwacja jest
    dotknięta awarią [start, koniec], gdy start <= termin <= koniec + N.
    Zwraca rezerwacje, którym przesunięto termin.
    """
    margin = datetime.timedelta(minutes=settings.OUTAGE_GRACE_MINUTES)
    outages = ServiceOutage.objects.filter(
        ended_at__isnull=False, ended_at__gte=clock.now() - OUTAGE_LOOKBACK
    )
    postponed_ids = []
    for outage in outages:
        new_deadline = outage.ended_at + margin
        affected = Reservation.objects.filter(
            status=Reservation.Status.ACTIVE,
            confirmation_deadline__gte=outage.started_at,
            confirmation_deadline__lt=new_deadline,
        )
        with transaction.atomic():
            ids = list(
                affected.select_for_update(skip_locked=True).values_list("pk", flat=True)
            )
            Reservation.objects.filter(pk__in=ids).update(
                confirmation_deadline=new_deadline
            )
            record_events(
                ids,
                ReservationEvent.Reason.DEADLINE_POSTPONED,
                from_status=Reservation.Status.ACTIVE,
                to_status=Reservation.Status.ACTIVE,
            )
        postponed_ids.extend(ids)
    return list(
        Reservation.objects.filter(pk__in=postponed_ids).select_related("user", "desk")
    )


def release_overdue_reservations():
    """Zwalnia aktywne rezerwacje, którym minął termin potwierdzenia.

    Zwraca listę zwolnionych rezerwacji (np. do wysłania powiadomień).
    Wiersze zablokowane przez trwający check-in są pomijane i trafią do
    kolejnego przebiegu – check-in ma pierwszeństwo przed zwolnieniem.
    """
    now = clock.now()
    overdue = Reservation.objects.filter(
        status=Reservation.Status.ACTIVE, confirmation_deadline__lte=now
    )
    ongoing = ServiceOutage.objects.filter(ended_at__isnull=True).order_by("started_at")
    first_ongoing = ongoing.first()
    if first_ongoing is not None:
        # RB-09: dopóki check-in nie działa, nie zwalniamy rezerwacji, których
        # termin przypadł w czasie awarii – nowy termin ustalimy po jej końcu.
        overdue = overdue.filter(confirmation_deadline__lt=first_ongoing.started_at)

    with transaction.atomic():
        ids = list(
            overdue.select_for_update(skip_locked=True).values_list("pk", flat=True)
        )
        Reservation.objects.filter(pk__in=ids).update(
            status=Reservation.Status.RELEASED
        )
        record_events(
            ids,
            ReservationEvent.Reason.NO_CHECK_IN,
            from_status=Reservation.Status.ACTIVE,
            to_status=Reservation.Status.RELEASED,
            at=now,
        )
    return list(
        Reservation.objects.filter(pk__in=ids).select_related("user", "desk")
    )


def process_deadlines():
    """Jeden przebieg zadania cyklicznego: najpierw RB-09, potem RB-05.

    Zwraca (przesunięte, zwolnione).
    """
    postponed = postpone_deadlines_after_outages()
    released = release_overdue_reservations()
    return postponed, released
