"""Kryteria akceptacji WF-02 – Check-in przez kod QR (analiza, punkt 3.3).

Dane wspólne: karencja 60 minut, wtorek 17.11.2026, aktywna rezerwacja
P1 (Kasia) na B-12 z godziną przyjścia 9:30, termin potwierdzenia 10:30.
"""

import datetime

import pytest
from django.utils import timezone

from apps.reservations.exceptions import (
    CheckInTooLate,
    CheckInWrongDay,
    WrongDeskScanned,
)
from apps.reservations.models import Reservation
from apps.reservations.services import check_in

from .factories import make_desk, make_reservation, make_user

TEST_DAY = datetime.date(2026, 11, 17)


@pytest.fixture
def p1_b12():
    return make_reservation(
        user=make_user("p1"),
        desk=make_desk("B-12"),
        date=TEST_DAY,
        arrival_time=datetime.time(9, 30),
    )


@pytest.mark.django_db
def test_correct_scenario_scan_at_9_47(set_now, p1_b12):
    """Status „potwierdzona” z czasem 9:47; nie zostanie zwolniona o 10:30."""
    set_now(2026, 11, 17, 9, 47)

    reservation = check_in(p1_b12.user, p1_b12.desk)

    assert reservation.status == Reservation.Status.CONFIRMED
    assert f"{timezone.localtime(reservation.checked_in_at):%H:%M}" == "09:47"


@pytest.mark.django_db
def test_boundary_10_29_59_accepted(set_now, p1_b12):
    set_now(2026, 11, 17, 10, 29, 59)

    assert check_in(p1_b12.user, p1_b12.desk).status == Reservation.Status.CONFIRMED


@pytest.mark.django_db
def test_boundary_10_30_00_rejected(set_now, p1_b12):
    set_now(2026, 11, 17, 10, 30, 0)

    with pytest.raises(CheckInTooLate):
        check_in(p1_b12.user, p1_b12.desk)


@pytest.mark.django_db
def test_exception_other_desk_b14(set_now, p1_b12):
    """Brak potwierdzenia B-12, informacja i propozycja przeniesienia na B-14."""
    b14 = make_desk("B-14")
    set_now(2026, 11, 17, 9, 40)

    with pytest.raises(WrongDeskScanned) as error:
        check_in(p1_b12.user, b14)

    p1_b12.refresh_from_db()
    assert "B-12" in str(error.value)
    assert error.value.scanned_desk == b14
    assert p1_b12.status == Reservation.Status.ACTIVE


@pytest.mark.django_db
def test_exception_after_release(set_now, p1_b12):
    """P1 zwolniona o 10:30, P2 zarezerwowała B-12 o 10:32, P1 skanuje o 10:35."""
    p1_b12.status = Reservation.Status.RELEASED
    p1_b12.save()
    set_now(2026, 11, 17, 10, 32)
    make_reservation(user=make_user("p2"), desk=p1_b12.desk, date=TEST_DAY)
    set_now(2026, 11, 17, 10, 35)

    with pytest.raises(CheckInTooLate, match="zwolniona o 10:30"):
        check_in(p1_b12.user, p1_b12.desk)


@pytest.mark.django_db
def test_exception_wrong_day(set_now, p1_b12):
    """Skan 16.11.2026 dla rezerwacji na 17.11.2026 jest odrzucony."""
    set_now(2026, 11, 16, 9, 47)

    with pytest.raises(CheckInWrongDay, match="tylko w dniu rezerwacji"):
        check_in(p1_b12.user, p1_b12.desk)
