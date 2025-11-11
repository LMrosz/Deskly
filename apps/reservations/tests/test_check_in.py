import datetime

import pytest

from apps.reservations.exceptions import (
    AlreadyCheckedIn,
    CheckInTooEarly,
    CheckInTooLate,
    CheckInWrongDay,
    NoReservationToday,
    WrongDeskScanned,
)
from apps.reservations.models import Reservation
from apps.reservations.exceptions import DeskAlreadyTaken
from apps.reservations.services import check_in, move_and_check_in

from .factories import make_desk, make_reservation, make_user

TEST_DAY = datetime.date(2026, 11, 17)


@pytest.fixture
def kasia_b12():
    """P1 ma aktywną rezerwację B-12 na 17.11.2026, przyjście 9:30."""
    return make_reservation(
        user=make_user("p1"),
        desk=make_desk("B-12"),
        date=TEST_DAY,
        arrival_time=datetime.time(9, 30),
    )


@pytest.mark.django_db
def test_check_in_confirms_reservation_with_time(set_now, kasia_b12):
    moment = set_now(2026, 11, 17, 9, 47)

    reservation = check_in(kasia_b12.user, kasia_b12.desk)

    assert reservation.status == Reservation.Status.CONFIRMED
    assert reservation.checked_in_at == moment


@pytest.mark.django_db
def test_check_in_without_any_reservation_is_rejected(set_now):
    set_now(2026, 11, 17, 9, 47)

    with pytest.raises(NoReservationToday):
        check_in(make_user(), make_desk())


@pytest.mark.django_db
def test_check_in_day_before_reservation_is_rejected(set_now, kasia_b12):
    """Kryterium WF-02, wyjątek „zły dzień”."""
    set_now(2026, 11, 16, 9, 47)

    with pytest.raises(CheckInWrongDay, match="17.11.2026"):
        check_in(kasia_b12.user, kasia_b12.desk)

    kasia_b12.refresh_from_db()
    assert kasia_b12.status == Reservation.Status.ACTIVE


@pytest.mark.django_db
def test_check_in_before_opening_hour_is_rejected(set_now, kasia_b12):
    set_now(2026, 11, 17, 6, 59)

    with pytest.raises(CheckInTooEarly, match="07:00"):
        check_in(kasia_b12.user, kasia_b12.desk)


@pytest.mark.django_db
def test_check_in_at_opening_hour_is_accepted(set_now, kasia_b12):
    set_now(2026, 11, 17, 7, 0)

    assert check_in(kasia_b12.user, kasia_b12.desk).checked_in_at is not None


@pytest.mark.django_db
def test_check_in_one_second_before_deadline_is_accepted(set_now, kasia_b12):
    """Kryterium WF-02, przypadek graniczny: 10:29:59 przyjęty."""
    set_now(2026, 11, 17, 10, 29, 59)

    assert check_in(kasia_b12.user, kasia_b12.desk).status == Reservation.Status.CONFIRMED


@pytest.mark.django_db
def test_check_in_at_deadline_is_rejected(set_now, kasia_b12):
    """Kryterium WF-02, przypadek graniczny: 10:30:00 już nie."""
    set_now(2026, 11, 17, 10, 30, 0)

    with pytest.raises(CheckInTooLate, match="10:30"):
        check_in(kasia_b12.user, kasia_b12.desk)


@pytest.mark.django_db
def test_check_in_after_release_is_rejected(set_now, kasia_b12):
    """Kryterium WF-02, wyjątek „po zwolnieniu”."""
    kasia_b12.status = Reservation.Status.RELEASED
    kasia_b12.save()
    make_reservation(user=make_user("p2"), desk=kasia_b12.desk, date=TEST_DAY)
    set_now(2026, 11, 17, 10, 35)

    with pytest.raises(CheckInTooLate, match="zwolniona o 10:30"):
        check_in(kasia_b12.user, kasia_b12.desk)


@pytest.mark.django_db
def test_scanning_other_desk_does_not_confirm(set_now, kasia_b12):
    """Kryterium WF-02, wyjątek „inne stanowisko”."""
    b14 = make_desk("B-14")
    set_now(2026, 11, 17, 9, 40)

    with pytest.raises(WrongDeskScanned, match="B-12") as error:
        check_in(kasia_b12.user, b14)

    kasia_b12.refresh_from_db()
    assert error.value.scanned_desk == b14
    assert kasia_b12.status == Reservation.Status.ACTIVE


@pytest.mark.django_db
def test_second_scan_reports_earlier_check_in(set_now, kasia_b12):
    set_now(2026, 11, 17, 9, 47)
    check_in(kasia_b12.user, kasia_b12.desk)
    set_now(2026, 11, 17, 11, 0)

    with pytest.raises(AlreadyCheckedIn, match="09:47"):
        check_in(kasia_b12.user, kasia_b12.desk)


@pytest.mark.django_db
def test_move_and_check_in_moves_reservation_to_scanned_desk(set_now, kasia_b12):
    b14 = make_desk("B-14")
    set_now(2026, 11, 17, 9, 40)

    reservation = move_and_check_in(kasia_b12, b14)

    assert reservation.desk == b14
    assert reservation.status == Reservation.Status.CONFIRMED


@pytest.mark.django_db
def test_move_to_taken_desk_keeps_original_reservation(set_now, kasia_b12):
    b14 = make_desk("B-14")
    make_reservation(user=make_user("p2"), desk=b14, date=TEST_DAY)
    set_now(2026, 11, 17, 9, 40)

    with pytest.raises(DeskAlreadyTaken):
        move_and_check_in(kasia_b12, b14)

    kasia_b12.refresh_from_db()
    assert kasia_b12.desk.code == "B-12"
    assert kasia_b12.status == Reservation.Status.ACTIVE
