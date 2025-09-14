import datetime

import pytest

from apps.desks.models import Desk
from apps.reservations.models import Reservation
from apps.reservations.selectors import free_desks, upcoming_reservations

from .factories import make_desk, make_reservation, make_user

DAY = datetime.date(2026, 11, 17)


@pytest.mark.django_db
def test_reserved_desk_is_not_free_on_that_day():
    reserved = make_desk("B-12")
    make_desk("B-14")
    make_reservation(desk=reserved, date=DAY)

    assert [d.code for d in free_desks(DAY)] == ["B-14"]


@pytest.mark.django_db
def test_reserved_desk_is_free_on_other_days():
    desk = make_desk("B-12")
    make_reservation(desk=desk, date=DAY)

    assert list(free_desks(DAY + datetime.timedelta(days=1))) == [desk]


@pytest.mark.django_db
def test_out_of_order_desk_is_never_free():
    make_desk("B-12", status=Desk.Status.OUT_OF_ORDER)

    assert list(free_desks(DAY)) == []


@pytest.mark.django_db
def test_desk_is_free_again_after_release():
    desk = make_desk("B-12")
    make_reservation(desk=desk, date=DAY, status=Reservation.Status.RELEASED)

    assert list(free_desks(DAY)) == [desk]


@pytest.mark.django_db
def test_upcoming_reservations_skip_past_days_and_other_users():
    user = make_user("p1")
    make_reservation(user=user, desk=make_desk("A-01"), date=DAY - datetime.timedelta(days=1))
    mine = make_reservation(user=user, desk=make_desk("A-02"), date=DAY)
    make_reservation(user=make_user("p2"), desk=make_desk("A-03"), date=DAY)

    assert list(upcoming_reservations(user, DAY)) == [mine]
