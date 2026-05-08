"""Statystyki zajętości biura dla zarządu (decyzje o wielkości powierzchni)."""

from dataclasses import dataclass

from django.db.models import Count, Q
from django.utils.translation import gettext_lazy as _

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


WEEKDAY_NAMES = [
    _("poniedziałek"),
    _("wtorek"),
    _("środa"),
    _("czwartek"),
    _("piątek"),
    _("sobota"),
    _("niedziela"),
]


@dataclass(frozen=True)
class WeekdayUsage:
    weekday: int
    days: int
    average_used: float
    average_used_percent: object

    @property
    def name(self):
        return WEEKDAY_NAMES[self.weekday]


def weekday_averages(usages):
    """Średnie zajęcie w poszczególne dni tygodnia – widać, kiedy biuro jest pełne."""
    by_weekday = {}
    for usage in usages:
        by_weekday.setdefault(usage.date.weekday(), []).append(usage)
    result = []
    for weekday in sorted(by_weekday):
        items = by_weekday[weekday]
        average = sum(item.used for item in items) / len(items)
        desks = sum(item.desks for item in items) / len(items)
        result.append(
            WeekdayUsage(
                weekday=weekday,
                days=len(items),
                average_used=round(average, 1),
                average_used_percent=_percent(average, desks),
            )
        )
    return result


@dataclass(frozen=True)
class UsageSummary:
    desks: int
    peak_used: int
    peak_date: object
    average_used: float

    @property
    def spare_at_peak(self):
        """Stanowiska wolne nawet w najbardziej obłożonym dniu."""
        return self.desks - self.peak_used

    @property
    def peak_used_percent(self):
        return _percent(self.peak_used, self.desks)


def usage_summary(usages):
    if not usages:
        return None
    peak = max(usages, key=lambda usage: usage.used)
    return UsageSummary(
        desks=peak.desks,
        peak_used=peak.used,
        peak_date=peak.date,
        average_used=round(sum(u.used for u in usages) / len(usages), 1),
    )
