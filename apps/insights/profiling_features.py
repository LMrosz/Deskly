"""Cechy zachowań rezerwacyjnych pracownika – wejście profilowania.

Zgodnie z ADR 0005 korzystamy tylko z historii rezerwacji z ograniczonego
okresu i tylko dla osób, które nie wniosły sprzeciwu.
"""

import datetime
from collections import defaultdict
from statistics import mean

from django.contrib.auth import get_user_model

from apps.core import clock
from apps.reservations.models import Reservation
from apps.teams.models import TeamDay

PROFILE_FEATURES = [
    "bookings_per_week",
    "no_show_rate",
    "late_cancel_rate",
    "lead_days",
    "monday_friday_share",
    "arrival_hour",
    "zone_loyalty",
    "team_day_share",
]
# Mniej rezerwacji to za mało, żeby mówić o nawykach.
MIN_RESERVATIONS = 3
FINISHED = [
    Reservation.Status.CONFIRMED,
    Reservation.Status.RELEASED,
    Reservation.Status.CANCELLED_LATE,
    Reservation.Status.CANCELLED_ON_TIME,
]


def profiled_users():
    """Aktywne konta bez sprzeciwu wobec profilowania."""
    return get_user_model().objects.filter(is_active=True, profiling_objected_at__isnull=True)


def team_days_by_user(users, start, end):
    pairs = TeamDay.objects.filter(date__range=(start, end), team__members__in=users).values_list(
        "team__members", "date"
    )
    result = defaultdict(set)
    for user_id, day in pairs:
        result[user_id].add(day)
    return result


def behaviour(users, start, end):
    """{id użytkownika: {cecha: wartość}} dla osób z co najmniej MIN_RESERVATIONS
    zakończonymi rezerwacjami w okresie [start, end]."""
    rows = Reservation.objects.filter(
        user__in=users, date__range=(start, end), status__in=FINISHED
    ).values_list("user_id", "date", "status", "created_at", "arrival_time", "desk__zone_id")
    by_user = defaultdict(list)
    for row in rows:
        by_user[row[0]].append(row)
    team_days = team_days_by_user(users, start, end)
    weeks = max(1.0, ((end - start).days + 1) / 7)

    result = {}
    for user_id, items in by_user.items():
        if len(items) < MIN_RESERVATIONS:
            continue
        statuses = [status for _, _, status, *_ in items]
        zones = defaultdict(int)
        for *_, zone in items:
            zones[zone] += 1
        result[user_id] = {
            "bookings_per_week": round(len(items) / weeks, 3),
            "no_show_rate": statuses.count(Reservation.Status.RELEASED) / len(items),
            "late_cancel_rate": statuses.count(Reservation.Status.CANCELLED_LATE) / len(items),
            "lead_days": mean(
                max(0, (day - clock.localtime(created).date()).days) for _, day, _, created, *_ in items
            ),
            "monday_friday_share": sum(1 for _, day, *_ in items if day.weekday() in (0, 4)) / len(items),
            "arrival_hour": mean(t.hour + t.minute / 60 for *_, t, _ in items),
            "zone_loyalty": max(zones.values()) / len(items),
            "team_day_share": sum(1 for _, day, *_ in items if day in team_days[user_id]) / len(items),
        }
    return result


def profiling_window(today=None):
    from django.conf import settings

    end = (today or clock.today()) - datetime.timedelta(days=1)
    return end - datetime.timedelta(days=settings.PROFILING_HISTORY_DAYS - 1), end
