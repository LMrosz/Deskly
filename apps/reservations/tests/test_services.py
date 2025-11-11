import datetime

import pytest

from apps.reservations.exceptions import (
    ConfirmationDeadlinePassed,
    DateInPast,
    DateOutsideHorizon,
    DeskAlreadyTaken,
    DeskOutOfOrder,
    InvalidArrivalTime,
    ReservationNotChangeable,
    UserAlreadyHasReservation,
)
from apps.desks.models import Desk
from apps.reservations.models import Reservation
from apps.reservations.services import create_reservation, swap_desk

from .factories import make_desk, make_user

NINE_THIRTY = datetime.time(9, 30)


@pytest.fixture
def booking_day(set_now):
    """Kryteria akceptacji: rezerwacja składana 10.11.2026 o 12:00."""
    set_now(2026, 11, 10, 12, 0)


@pytest.mark.django_db
def test_create_reservation_makes_active_reservation(booking_day):
    reservation = create_reservation(
        make_user(), make_desk(), datetime.date(2026, 11, 17), NINE_THIRTY
    )

    assert reservation.status == Reservation.Status.ACTIVE
    assert reservation.arrival_time == NINE_THIRTY


@pytest.mark.django_db
def test_booking_on_last_day_of_horizon_is_allowed(booking_day):
    create_reservation(make_user(), make_desk(), datetime.date(2026, 11, 24), NINE_THIRTY)


@pytest.mark.django_db
def test_booking_after_horizon_is_rejected(booking_day):
    with pytest.raises(DateOutsideHorizon, match="14 dni"):
        create_reservation(
            make_user(), make_desk(), datetime.date(2026, 11, 25), NINE_THIRTY
        )


@pytest.mark.django_db
def test_booking_in_the_past_is_rejected(booking_day):
    with pytest.raises(DateInPast):
        create_reservation(make_user(), make_desk(), datetime.date(2026, 11, 9), NINE_THIRTY)


@pytest.mark.django_db
@pytest.mark.parametrize("arrival", [datetime.time(6, 45), datetime.time(9, 10)])
def test_booking_with_invalid_arrival_time_is_rejected(booking_day, arrival):
    with pytest.raises(InvalidArrivalTime):
        create_reservation(make_user(), make_desk(), datetime.date(2026, 11, 17), arrival)


@pytest.mark.django_db
def test_booking_out_of_order_desk_is_rejected(booking_day):
    desk = make_desk(status=Desk.Status.OUT_OF_ORDER)

    with pytest.raises(DeskOutOfOrder):
        create_reservation(make_user(), desk, datetime.date(2026, 11, 17), NINE_THIRTY)


@pytest.mark.django_db
def test_same_day_booking_is_allowed_before_deadline(set_now):
    set_now(2026, 11, 17, 10, 0)

    create_reservation(make_user(), make_desk(), datetime.date(2026, 11, 17), NINE_THIRTY)


@pytest.mark.django_db
def test_same_day_booking_is_rejected_after_deadline(set_now):
    set_now(2026, 11, 17, 10, 30)

    with pytest.raises(ConfirmationDeadlinePassed):
        create_reservation(
            make_user(), make_desk(), datetime.date(2026, 11, 17), NINE_THIRTY
        )


@pytest.mark.django_db
def test_second_reservation_on_same_day_is_rejected(booking_day):
    """Kryterium WF-01, wyjątek RB-01."""
    user = make_user()
    day = datetime.date(2026, 11, 17)
    existing = create_reservation(user, make_desk("B-07"), day, NINE_THIRTY)

    with pytest.raises(UserAlreadyHasReservation, match="B-07") as error:
        create_reservation(user, make_desk("B-12"), day, NINE_THIRTY)

    assert error.value.existing == existing
    assert Reservation.objects.count() == 1


@pytest.mark.django_db
def test_booking_desk_held_by_someone_else_is_rejected(booking_day):
    desk = make_desk()
    day = datetime.date(2026, 11, 17)
    create_reservation(make_user("p1"), desk, day, NINE_THIRTY)

    with pytest.raises(DeskAlreadyTaken):
        create_reservation(make_user("p2"), desk, day, NINE_THIRTY)


@pytest.mark.django_db
def test_simultaneous_booking_of_same_desk_creates_one_reservation(
    booking_day, monkeypatch
):
    """Kryterium WF-01, przypadek współbieżny.

    Symulujemy drugą osobę, której sprawdzenia przeszły zanim pierwsza
    zapisała rezerwację: wyłączamy sprawdzenie i zostawiamy decyzję bazie.
    """
    desk = make_desk()
    day = datetime.date(2026, 11, 17)
    create_reservation(make_user("p1"), desk, day, NINE_THIRTY)
    monkeypatch.setattr(
        "apps.reservations.services.booking._holding_reservation", lambda **kwargs: None
    )

    with pytest.raises(DeskAlreadyTaken):
        create_reservation(make_user("p2"), desk, day, NINE_THIRTY)

    assert Reservation.objects.filter(desk=desk, date=day).count() == 1


@pytest.mark.django_db
def test_swap_moves_reservation_to_free_desk(booking_day):
    reservation = create_reservation(
        make_user(), make_desk("B-07"), datetime.date(2026, 11, 17), NINE_THIRTY
    )

    swap_desk(reservation, make_desk("B-12"))
    reservation.refresh_from_db()

    assert reservation.desk.code == "B-12"
    assert reservation.arrival_time == NINE_THIRTY


@pytest.mark.django_db
def test_swap_to_taken_desk_is_rejected(booking_day):
    day = datetime.date(2026, 11, 17)
    taken = make_desk("B-12")
    create_reservation(make_user("p2"), taken, day, NINE_THIRTY)
    reservation = create_reservation(make_user("p1"), make_desk("B-07"), day, NINE_THIRTY)

    with pytest.raises(DeskAlreadyTaken):
        swap_desk(reservation, taken)


@pytest.mark.django_db
def test_swap_of_confirmed_reservation_is_rejected(booking_day):
    reservation = create_reservation(
        make_user(), make_desk("B-07"), datetime.date(2026, 11, 17), NINE_THIRTY
    )
    reservation.status = Reservation.Status.CONFIRMED
    reservation.save()

    with pytest.raises(ReservationNotChangeable):
        swap_desk(reservation, make_desk("B-12"))
