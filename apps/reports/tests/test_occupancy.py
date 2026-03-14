import datetime

import pytest
from django.utils import timezone

from apps.reports.occupancy import DayUsage, daily_usage, usage_summary, weekday_averages
from apps.reservations.models import Reservation, ReservationEvent
from apps.reservations.tests.factories import make_desk, make_reservation, make_user

Status = Reservation.Status
TUESDAY = datetime.date(2026, 11, 17)


def reservation(number, status=Status.ACTIVE, checked_in=False, date=TUESDAY):
    item = make_reservation(
        user=make_user(f"u{number}"), desk=make_desk(f"B-{number}"), date=date, status=status
    )
    if checked_in:
        ReservationEvent.objects.create(
            reservation=item,
            from_status=Status.ACTIVE,
            to_status=Status.CONFIRMED,
            reason=ReservationEvent.Reason.CHECK_IN,
            occurred_at=timezone.make_aware(datetime.datetime(2026, 11, 17, 9, 0)),
        )
    return item


def test_percentages():
    usage = DayUsage(date=TUESDAY, desks=8, reserved=6, used=2)

    assert (usage.reserved_percent, usage.used_percent) == (75.0, 25.0)
    assert DayUsage(date=TUESDAY, desks=0, reserved=0, used=0).used_percent is None


@pytest.mark.django_db
def test_daily_usage_counts_reserved_and_used_desks():
    reservation(1, Status.CONFIRMED, checked_in=True)
    reservation(2, Status.CONFIRMED, checked_in=True)
    reservation(3, Status.RELEASED)
    reservation(4, Status.CANCELLED_ON_TIME)
    make_desk("B-5")

    wednesday = TUESDAY + datetime.timedelta(days=1)
    tuesday_usage, wednesday_usage = daily_usage([TUESDAY, wednesday])

    assert tuesday_usage == DayUsage(date=TUESDAY, desks=5, reserved=3, used=2)
    assert wednesday_usage == DayUsage(date=wednesday, desks=5, reserved=0, used=0)


def test_weekday_averages():
    usages = [
        DayUsage(date=datetime.date(2026, 11, 16), desks=10, reserved=4, used=3),
        DayUsage(date=datetime.date(2026, 11, 17), desks=10, reserved=9, used=8),
        DayUsage(date=datetime.date(2026, 11, 24), desks=10, reserved=9, used=9),
    ]

    monday, tuesday = weekday_averages(usages)

    assert (monday.name, monday.days, monday.average_used) == ("poniedziałek", 1, 3.0)
    assert (tuesday.name, tuesday.days, tuesday.average_used) == ("wtorek", 2, 8.5)
    assert tuesday.average_used_percent == 85.0


def test_summary_shows_peak_and_spare_desks():
    usages = [
        DayUsage(date=datetime.date(2026, 11, 16), desks=80, reserved=40, used=30),
        DayUsage(date=datetime.date(2026, 11, 17), desks=80, reserved=75, used=62),
    ]

    summary = usage_summary(usages)

    assert (summary.peak_used, summary.peak_date) == (62, datetime.date(2026, 11, 17))
    assert summary.spare_at_peak == 18
    assert summary.peak_used_percent == 77.5
    assert summary.average_used == 46.0
    assert usage_summary([]) is None
