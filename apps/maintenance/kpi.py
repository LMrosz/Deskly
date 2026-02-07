"""Wskaźniki zarządcy biura: tempo zlecania napraw i sprawność stanowisk."""

import datetime

from django.db.models import Exists, OuterRef
from django.utils import timezone

from apps.core import clock
from apps.reports.kpi import Ratio
from apps.reservations.models import Reservation, ReservationEvent

from .models import FaultReport


def next_working_day(day):
    day += datetime.timedelta(days=1)
    while day.weekday() >= 5:
        day += datetime.timedelta(days=1)
    return day


def repair_order_deadline(report):
    """Koniec następnego dnia roboczego po dniu zgłoszenia (czas lokalny)."""
    reported_on = clock.localtime(report.reported_at).date()
    deadline_day = next_working_day(reported_on) + datetime.timedelta(days=1)
    return timezone.make_aware(datetime.datetime.combine(deadline_day, datetime.time.min))


def repairs_ordered_on_time(start, end):
    """Zgłoszenia z okresu, dla których naprawę zlecono w ciągu 1 dnia roboczego.

    Zgłoszenia, którym termin jeszcze nie minął, a naprawy nie zlecono, pomijamy.
    """
    now = clock.now()
    on_time = total = 0
    reports = FaultReport.objects.filter(
        reported_at__date__gte=start, reported_at__date__lte=end
    )
    for report in reports.only("reported_at", "repair_ordered_at"):
        deadline = repair_order_deadline(report)
        if report.repair_ordered_at is None and now < deadline:
            continue
        total += 1
        if report.repair_ordered_at is not None and report.repair_ordered_at < deadline:
            on_time += 1
    return Ratio(on_time, total)


def reservations_on_operational_desks(days):
    """Zrealizowane rezerwacje, przy których nikt nie zgłosił usterki stanowiska."""
    realized = Reservation.objects.filter(
        date__in=days, events__reason=ReservationEvent.Reason.CHECK_IN
    ).distinct()
    faulty = FaultReport.objects.filter(
        desk=OuterRef("desk"), reported_at__date=OuterRef("date")
    )
    total = realized.count()
    return Ratio(total - realized.filter(Exists(faulty)).count(), total)
