"""Statystyki zajętości biura dla zarządu (decyzje o wielkości powierzchni)."""

from dataclasses import dataclass

from django.db.models import Count, Q

from apps.desks.models import Desk
from apps.reservations.models import Reservation, ReservationEvent

Status = Reservation.Status

# Rezerwacje, które nie blokowały stanowiska w dniu przyjścia.
NOT_BLOCKING = [Status.CANCELLED_ON_TIME, Status.CANCELLED_DESK_FAULT]


def _percent(part, whole):
    return round(100 * part / whole, 1) if whole else None


@dataclass(frozen=True)
class DayUsage:
    date: object
    desks: int
    reserved: int
    used: int

    @property
    def reserved_percent(self):
        return _percent(self.reserved, self.desks)

    @property
    def used_percent(self):
        return _percent(self.used, self.desks)


def daily_usage(days):
    """Dla każdego dnia: stanowiska, zarezerwowane i faktycznie używane (check-in)."""
    desks = Desk.objects.count()
    counts = {
        row["date"]: row
        for row in Reservation.objects.filter(date__in=days)
        .values("date")
        .annotate(
            reserved=Count("pk", filter=~Q(status__in=NOT_BLOCKING), distinct=True),
            used=Count(
                "pk",
                filter=Q(events__reason=ReservationEvent.Reason.CHECK_IN),
                distinct=True,
            ),
        )
    }
    return [
        DayUsage(
            date=day,
            desks=desks,
            reserved=counts.get(day, {}).get("reserved", 0),
            used=counts.get(day, {}).get("used", 0),
        )
        for day in days
    ]
