import datetime

import pytest
from django.utils import timezone

from apps.maintenance.kpi import (
    next_working_day,
    repairs_ordered_on_time,
    reservations_on_operational_desks,
)
from apps.maintenance.models import FaultReport
from apps.reports.kpi import Ratio
from apps.reservations.models import Reservation, ReservationEvent
from apps.reservations.tests.factories import make_desk, make_reservation, make_user

TUESDAY = datetime.date(2026, 11, 17)


def at(day, hour):
    return timezone.make_aware(datetime.datetime(2026, 11, day, hour, 0))


def fault(desk, reported, ordered=None):
    report = FaultReport.objects.create(desk=desk, reported_by=make_user(f"r{FaultReport.objects.count()}"), description="x")
    FaultReport.objects.filter(pk=report.pk).update(reported_at=reported, repair_ordered_at=ordered)
    return report


def test_next_working_day_skips_weekend():
    assert next_working_day(datetime.date(2026, 11, 20)) == datetime.date(2026, 11, 23)
    assert next_working_day(TUESDAY) == datetime.date(2026, 11, 18)


@pytest.mark.django_db
def test_repair_must_be_ordered_by_end_of_next_working_day(set_now):
    fault(make_desk("A-1"), at(17, 9), ordered=at(18, 16))   # w terminie
    fault(make_desk("A-2"), at(17, 9), ordered=at(19, 8))    # za późno
    fault(make_desk("A-3"), at(20, 15), ordered=at(23, 17))  # piątek -> poniedziałek
    fault(make_desk("A-4"), at(16, 9))                       # nie zlecono, termin minął
    fault(make_desk("A-5"), at(18, 9))                       # nie zlecono, jeszcze jest czas
    set_now(2026, 11, 18, 12, 0)

    assert repairs_ordered_on_time(datetime.date(2026, 11, 1), datetime.date(2026, 11, 30)) == Ratio(2, 4)


@pytest.mark.django_db
def test_realized_reservations_on_operational_desks():
    def realized(code):
        reservation = make_reservation(user=make_user(f"u-{code}"), desk=make_desk(code))
        ReservationEvent.objects.create(
            reservation=reservation,
            from_status=Reservation.Status.ACTIVE,
            to_status=Reservation.Status.CONFIRMED,
            reason=ReservationEvent.Reason.CHECK_IN,
            occurred_at=at(17, 9),
        )
        return reservation

    realized("B-1")
    faulty = realized("B-2")
    fault(faulty.desk, at(17, 11))
    make_reservation(user=make_user("p9"), desk=make_desk("B-3"))  # niezrealizowana

    assert reservations_on_operational_desks([TUESDAY]) == Ratio(1, 2)
