import datetime

import pytest

from apps.reservations.exceptions import CancellationTooLate, ReservationNotCancellable
from apps.reservations.models import Reservation
from apps.reservations.selectors import free_desks
from apps.reservations.services import cancel_reservation

from .factories import make_reservation

TEST_DAY = datetime.date(2026, 11, 17)


@pytest.fixture
def nine_o_clock():
    return make_reservation(date=TEST_DAY, arrival_time=datetime.time(9, 0))


@pytest.mark.django_db
def test_cancel_before_arrival_is_on_time(set_now, nine_o_clock):
    set_now(2026, 11, 17, 8, 40)

    reservation = cancel_reservation(nine_o_clock)

    assert reservation.status == Reservation.Status.CANCELLED_ON_TIME


@pytest.mark.django_db
def test_cancel_day_before_is_on_time(set_now, nine_o_clock):
    set_now(2026, 11, 16, 18, 5)

    assert cancel_reservation(nine_o_clock).status == Reservation.Status.CANCELLED_ON_TIME


@pytest.mark.django_db
def test_cancel_after_arrival_is_late(set_now, nine_o_clock):
    set_now(2026, 11, 17, 9, 20)

    assert cancel_reservation(nine_o_clock).status == Reservation.Status.CANCELLED_LATE


@pytest.mark.django_db
def test_cancel_exactly_at_arrival_is_late(set_now, nine_o_clock):
    set_now(2026, 11, 17, 9, 0)

    assert cancel_reservation(nine_o_clock).status == Reservation.Status.CANCELLED_LATE


@pytest.mark.django_db
def test_cancel_after_deadline_is_rejected(set_now, nine_o_clock):
    set_now(2026, 11, 17, 10, 0)

    with pytest.raises(CancellationTooLate):
        cancel_reservation(nine_o_clock)


@pytest.mark.django_db
def test_cancelled_reservation_cannot_be_cancelled_again(set_now, nine_o_clock):
    set_now(2026, 11, 17, 8, 0)
    cancel_reservation(nine_o_clock)

    with pytest.raises(ReservationNotCancellable):
        cancel_reservation(nine_o_clock)


@pytest.mark.django_db
def test_confirmed_reservation_cannot_be_cancelled(set_now, nine_o_clock):
    nine_o_clock.status = Reservation.Status.CONFIRMED
    nine_o_clock.save()
    set_now(2026, 11, 17, 9, 30)

    with pytest.raises(ReservationNotCancellable):
        cancel_reservation(nine_o_clock)


@pytest.mark.django_db
def test_cancelled_desk_becomes_free(set_now, nine_o_clock):
    set_now(2026, 11, 17, 8, 0)

    cancel_reservation(nine_o_clock)

    assert nine_o_clock.desk in free_desks(TEST_DAY)
