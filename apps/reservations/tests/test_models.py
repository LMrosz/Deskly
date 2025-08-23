import pytest

from apps.reservations.models import Reservation

from .factories import make_reservation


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
