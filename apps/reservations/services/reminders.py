"""Wybór rezerwacji, którym należy się przypomnienie (WF-04, RB-07).

Pomijamy osoby, które wyłączyły przypomnienia w ustawieniach konta.

Funkcje od razu oznaczają rezerwacje jako „przypomniane”, więc kolejne
uruchomienie zadania nie wyśle drugiej wiadomości.
"""

import datetime

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.core import clock

from ..models import Reservation


def _parse_time(value):
    return datetime.datetime.strptime(value, "%H:%M").time()


def _claim(queryset, field):
    now = clock.now()
    with transaction.atomic():
        ids = list(
            queryset.select_for_update(skip_locked=True).values_list("pk", flat=True)
        )
        Reservation.objects.filter(pk__in=ids).update(**{field: now})
    return list(Reservation.objects.filter(pk__in=ids).select_related("user", "desk"))


def claim_evening_reminders():
    """O 18:00 dla rezerwacji na jutro, które istniały o 18:00."""
    now = clock.localtime(clock.now())
    evening = _parse_time(settings.EVENING_REMINDER_TIME)
    if now.time() < evening:
        return []
    cutoff = timezone.make_aware(datetime.datetime.combine(now.date(), evening))
    due = Reservation.objects.filter(
        status=Reservation.Status.ACTIVE,
        user__email_reminders=True,
        date=now.date() + datetime.timedelta(days=1),
        evening_reminder_sent_at__isnull=True,
        created_at__lte=cutoff,
    )
    return _claim(due, "evening_reminder_sent_at")


def claim_morning_reminders():
    """W dniu rezerwacji, N minut przed godziną przyjścia."""
    now = clock.localtime(clock.now())
    horizon = now + datetime.timedelta(minutes=settings.MORNING_REMINDER_MINUTES)
    latest_arrival = horizon.time() if horizon.date() == now.date() else datetime.time.max
    due = Reservation.objects.filter(
        status=Reservation.Status.ACTIVE,
        user__email_reminders=True,
        date=now.date(),
        arrival_time__lte=latest_arrival,
        confirmation_deadline__gt=now,
        morning_reminder_sent_at__isnull=True,
    )
    return _claim(due, "morning_reminder_sent_at")
