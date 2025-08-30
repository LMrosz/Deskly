import datetime

import pytest
from django.db import IntegrityError
from django.utils import timezone

from apps.reservations.models import Reservation

from .factories import make_desk, make_reservation, make_user


@pytest.mark.django_db
def test_new_reservation_is_active_and_holds_desk():
    reservation = make_reservation()

    assert reservation.status == Reservation.Status.ACTIVE
    assert reservation.holds_desk


@pytest.mark.django_db
def test_confirmed_reservation_holds_desk():
    reservation = make_reservation(status=Reservation.Status.CONFIRMED)

    assert reservation.holds_desk


@pytest.mark.django_db
@pytest.mark.parametrize(
    "status",
    [
        Reservation.Status.CANCELLED_ON_TIME,
        Reservation.Status.CANCELLED_LATE,
        Reservation.Status.RELEASED,
        Reservation.Status.CANCELLED_DESK_FAULT,
    ],
)
def test_finished_reservation_does_not_hold_desk(status):
    assert not make_reservation(status=status).holds_desk


@pytest.mark.django_db
def test_reservation_string_contains_desk_and_date():
    reservation = make_reservation()

    assert str(reservation).startswith("B-12 – 17.11.2026")


@pytest.mark.django_db
def test_confirmation_deadline_is_arrival_plus_grace_period():
    reservation = make_reservation(arrival_time=datetime.time(9, 30))

    deadline = timezone.localtime(reservation.confirmation_deadline)

    assert (deadline.date(), deadline.time()) == (
        datetime.date(2026, 11, 17),
        datetime.time(10, 30),
    )


@pytest.mark.django_db
def test_confirmation_deadline_respects_configured_grace_period(settings):
    settings.GRACE_PERIOD_MINUTES = 15
    reservation = make_reservation(arrival_time=datetime.time(9, 30))

    assert timezone.localtime(reservation.confirmation_deadline).time() == datetime.time(
        9, 45
    )


@pytest.mark.django_db
def test_desk_cannot_be_held_twice_on_same_day():
    desk = make_desk()
    make_reservation(user=make_user("p1"), desk=desk)

    with pytest.raises(IntegrityError):
        make_reservation(user=make_user("p2"), desk=desk)


@pytest.mark.django_db
def test_desk_can_be_booked_again_after_cancellation():
    desk = make_desk()
    make_reservation(
        user=make_user("p1"), desk=desk, status=Reservation.Status.CANCELLED_ON_TIME
    )

    make_reservation(user=make_user("p2"), desk=desk)


@pytest.mark.django_db
def test_user_cannot_hold_two_desks_on_same_day():
    user = make_user()
    make_reservation(user=user, desk=make_desk("B-07"))

    with pytest.raises(IntegrityError):
        make_reservation(user=user, desk=make_desk("B-12"))
