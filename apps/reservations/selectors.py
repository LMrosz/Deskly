"""Zapytania odczytujące rezerwacje i dostępność stanowisk."""

import datetime
from dataclasses import dataclass

from django.db.models import Count, Q

from apps.desks.models import Desk

from .models import Reservation


def free_desks(date):
    """Wolne stanowisko: sprawne i bez aktywnej ani potwierdzonej rezerwacji."""
    taken = Reservation.objects.filter(
        date=date, status__in=Reservation.HOLDING_STATUSES
    ).values("desk_id")
    return (
        Desk.objects.filter(status=Desk.Status.OPERATIONAL)
        .exclude(pk__in=taken)
        .select_related("zone")
    )


def upcoming_reservations(user, from_date):
    return (
        Reservation.objects.filter(user=user, date__gte=from_date)
        .select_related("desk", "desk__zone")
        .order_by("date")
    )


# Anulowane w terminie lub przez usterkę nie świadczą o niewykorzystaniu stanowiska.
_NOT_COUNTED = (Reservation.Status.CANCELLED_ON_TIME, Reservation.Status.CANCELLED_DESK_FAULT)


@dataclass
class BookingSummary:
    next_reservation: object
    upcoming: int
    past: int
    confirmed: int
    released: int

    @property
    def confirmed_percent(self):
        return round(100 * self.confirmed / self.past) if self.past else None


def booking_summary(user, today, days=30):
    """Najbliższa rezerwacja i obecności z ostatnich `days` dni (bez dzisiaj)."""
    upcoming = Reservation.objects.filter(
        user=user, date__gte=today, status__in=Reservation.HOLDING_STATUSES
    ).select_related("desk")
    past = Reservation.objects.filter(
        user=user, date__gte=today - datetime.timedelta(days=days), date__lt=today
    ).aggregate(
        total=Count("pk", filter=~Q(status__in=_NOT_COUNTED)),
        confirmed=Count("pk", filter=Q(status=Reservation.Status.CONFIRMED)),
        released=Count("pk", filter=Q(status=Reservation.Status.RELEASED)),
    )
    return BookingSummary(
        next_reservation=upcoming.order_by("date").first(),
        upcoming=upcoming.count(),
        past=past["total"],
        confirmed=past["confirmed"],
        released=past["released"],
    )
