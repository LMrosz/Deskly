"""KPI liczone ze zdarzeń zapisanych przez prawdziwe serwisy (RB-08)."""

import datetime

import pytest

from apps.reports.kpi import Ratio, recovered_capacity, unused_reservation_rate
from apps.reservations.services import (
    cancel_reservation,
    check_in,
    create_reservation,
    release_overdue_reservations,
)
from apps.reservations.tests.factories import make_desk, make_user

TUESDAY = datetime.date(2026, 11, 17)


@pytest.mark.django_db
def test_one_office_day(set_now):
    p1, p2, p3, p4 = (make_user(f"p{n}") for n in range(1, 5))
    b12, b14, b16 = make_desk("B-12"), make_desk("B-14"), make_desk("B-16")

    set_now(2026, 11, 10, 12, 0)
    create_reservation(p1, b12, TUESDAY, datetime.time(9, 0))
    create_reservation(p2, b14, TUESDAY, datetime.time(9, 0))
    late_cancel = create_reservation(p4, b16, TUESDAY, datetime.time(9, 0))

    set_now(2026, 11, 17, 8, 50)
    check_in(p1, b12)
    set_now(2026, 11, 17, 9, 20)
    cancel_reservation(late_cancel)
    set_now(2026, 11, 17, 10, 0, 30)
    release_overdue_reservations()
    set_now(2026, 11, 17, 10, 5)
    create_reservation(p3, b14, TUESDAY, datetime.time(10, 15))
    set_now(2026, 11, 17, 10, 10)
    check_in(p3, b14)

    # p1 i p3 wykorzystane; p2 zwolniona, p4 anulowana po godzinie przyjścia.
    assert unused_reservation_rate([TUESDAY]) == Ratio(2, 4)
    # Zwolnione B-14 zajęła tego samego dnia p3.
    assert recovered_capacity([TUESDAY]) == Ratio(1, 1)
