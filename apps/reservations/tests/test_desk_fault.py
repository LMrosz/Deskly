import datetime

import pytest

from apps.reservations.models import Reservation, ReservationEvent
from apps.reservations.services import cancel_for_desk_fault

from .factories import make_desk, make_reservation, make_user

Status = Reservation.Status


@pytest.mark.django_db
def test_cancels_active_reservations_from_today(set_now):
    b12 = make_desk("B-12")
    yesterday = make_reservation(user=make_user("p1"), desk=b12, date=datetime.date(2026, 11, 16))
    today = make_reservation(user=make_user("p2"), desk=b12, date=datetime.date(2026, 11, 17))
    later = make_reservation(user=make_user("p3"), desk=b12, date=datetime.date(2026, 11, 20))
    other_desk = make_reservation(user=make_user("p4"), desk=make_desk("B-14"))
    set_now(2026, 11, 17, 8, 0)

    cancelled = cancel_for_desk_fault(b12)

    assert {r.pk for r in cancelled} == {today.pk, later.pk}
    for reservation in (yesterday, other_desk):
        reservation.refresh_from_db()
        assert reservation.status == Status.ACTIVE
    later.refresh_from_db()
    assert later.status == Status.CANCELLED_DESK_FAULT
    assert later.events.get().reason == ReservationEvent.Reason.DESK_FAULT


@pytest.mark.django_db
def test_keeps_confirmed_reservation(set_now):
    reservation = make_reservation(status=Status.CONFIRMED)
    set_now(2026, 11, 17, 10, 0)

    assert cancel_for_desk_fault(reservation.desk) == []
