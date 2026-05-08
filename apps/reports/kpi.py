"""Wskaźniki KPI liczone wyłącznie z ewidencji zdarzeń rezerwacji (RB-08)."""

import datetime
from dataclasses import dataclass

from django.conf import settings
from django.db.models import Exists, OuterRef
from django.utils.translation import gettext_lazy

from apps.core import clock

from apps.reservations.models import Reservation, ReservationEvent

Reason = ReservationEvent.Reason
Status = Reservation.Status


@dataclass(frozen=True)
class Ratio:
    numerator: int
    denominator: int

    @property
    def percent(self):
        if not self.denominator:
            return None
        return round(100 * self.numerator / self.denominator, 1)


def _reservations_with_event(days, **event_filters):
    return Reservation.objects.filter(
        date__in=days, **{f"events__{key}": value for key, value in event_filters.items()}
    ).distinct()


def unused_reservation_rate(days):
    """KPI-1: niewykorzystane / aktywne o godzinie przyjścia.

    Niewykorzystana = zwolniona automatycznie albo anulowana po godzinie przyjścia.
    Do mianownika nie wchodzą anulowane w terminie ani anulowane z powodu usterki.
    """
    unused = _reservations_with_event(
        days, to_status__in=[Status.RELEASED, Status.CANCELLED_LATE]
    )
    used = _reservations_with_event(days, to_status=Status.CONFIRMED)
    desk_fault = _reservations_with_event(days, reason=Reason.DESK_FAULT)

    unused_count = unused.exclude(pk__in=desk_fault).count()
    used_count = used.exclude(pk__in=desk_fault).exclude(pk__in=unused).count()
    return Ratio(unused_count, unused_count + used_count)


def recovered_capacity(days):
    """KPI-3: zwolnione automatycznie stanowiska, na których tego samego dnia
    ktoś inny wykonał check-in."""
    released = _reservations_with_event(days, reason=Reason.NO_CHECK_IN)
    checked_in_by_someone_else = (
        Reservation.objects.filter(
            desk=OuterRef("desk"),
            date=OuterRef("date"),
            events__reason=Reason.CHECK_IN,
        )
        .exclude(user=OuterRef("user"))
    )
    recovered = released.filter(Exists(checked_in_by_someone_else))
    return Ratio(recovered.count(), released.count())


@dataclass(frozen=True)
class KpiRow:
    label: str
    days: list
    unused: Ratio
    recovered: Ratio


@dataclass(frozen=True)
class KpiReport:
    start: datetime.date
    end: datetime.date
    rows: list
    outage_days: list


def working_days(start, end):
    days = []
    day = start
    while day <= end:
        if day.weekday() < 5:
            days.append(day)
        day += datetime.timedelta(days=1)
    return days


def days_with_postponed_deadlines(days):
    """Dni, w których obowiązywało przesunięcie terminów z powodu awarii (RB-09)."""
    return sorted(
        ReservationEvent.objects.filter(
            reason=Reason.DEADLINE_POSTPONED, reservation__date__in=days
        )
        .values_list("reservation__date", flat=True)
        .distinct()
    )


def build_report(start, end):
    """Raport za okres: łącznie, dni szczytowe i osobno dni z awarią.

    Dzień bieżący nie jest jeszcze zamknięty, więc raport kończy się na wczoraj.
    """
    end = min(end, clock.today() - datetime.timedelta(days=1))
    days = working_days(start, end)
    outage = days_with_postponed_deadlines(days)
    normal = [day for day in days if day not in outage]
    peak = [day for day in normal if day.weekday() in settings.KPI_PEAK_WEEKDAYS]

    rows = [
        _row(gettext_lazy("Wszystkie dni robocze"), normal),
        _row(gettext_lazy("Dni szczytowe"), peak),
        _row(gettext_lazy("Dni z przesunięciem terminów (RB-09)"), outage),
    ]
    return KpiReport(start=start, end=end, rows=rows, outage_days=outage)


def _row(label, days):
    return KpiRow(
        label=label,
        days=days,
        unused=unused_reservation_rate(days),
        recovered=recovered_capacity(days),
    )
