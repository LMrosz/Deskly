"""Kryteria akceptacji WF-01 – Rezerwacja stanowiska (analiza, punkt 3.3).

Dane wspólne: karencja 60 minut, data testowa wtorek 17.11.2026,
stanowisko B-12 sprawne, pracownicy P1 (Kasia) i P2.
"""

import datetime
import threading

import pytest
from django.db import connection
from django.utils import timezone

from apps.reservations.exceptions import (
    BookingError,
    DateOutsideHorizon,
    UserAlreadyHasReservation,
)
from apps.reservations.models import Reservation
from apps.reservations.selectors import free_desks
from apps.reservations.services import create_reservation

from .factories import make_desk, make_user

TEST_DAY = datetime.date(2026, 11, 17)
NINE_THIRTY = datetime.time(9, 30)


@pytest.fixture
def now_10_11_noon(set_now):
    set_now(2026, 11, 10, 12, 0)


@pytest.mark.django_db
def test_correct_scenario(now_10_11_noon):
    """Rezerwacja aktywna, termin 10:30, B-12 znika z listy wolnych dla wszystkich."""
    b12 = make_desk("B-12")
    p1 = make_user("p1")

    reservation = create_reservation(p1, b12, TEST_DAY, NINE_THIRTY)

    assert reservation.status == Reservation.Status.ACTIVE
    assert f"{timezone.localtime(reservation.confirmation_deadline):%H:%M}" == "10:30"
    assert b12 not in free_desks(TEST_DAY)


@pytest.mark.django_db
def test_exception_rb01_second_desk_same_day(now_10_11_noon):
    """Brak drugiej rezerwacji, informacja o B-07 i propozycja zamiany."""
    p1 = make_user("p1")
    create_reservation(p1, make_desk("B-07"), TEST_DAY, NINE_THIRTY)

    with pytest.raises(UserAlreadyHasReservation) as error:
        create_reservation(p1, make_desk("B-12"), TEST_DAY, NINE_THIRTY)

    assert error.value.existing.desk.code == "B-07"
    assert "zamienić" in str(error.value)
    assert p1.reservations.count() == 1


@pytest.mark.django_db
def test_boundary_rb02_horizon(now_10_11_noon):
    """24.11 można rezerwować, 25.11 już nie (14 dni naprzód)."""
    create_reservation(make_user("p1"), make_desk("B-12"), datetime.date(2026, 11, 24), NINE_THIRTY)

    with pytest.raises(DateOutsideHorizon, match="14 dni naprzód"):
        create_reservation(
            make_user("p2"), make_desk("B-14"), datetime.date(2026, 11, 25), NINE_THIRTY
        )


@pytest.mark.django_db(transaction=True)
def test_concurrent_booking_creates_exactly_one_reservation(now_10_11_noon):
    """P1 i P2 rezerwują B-12 niemal jednocześnie – powstaje dokładnie jedna."""
    if connection.vendor != "postgresql":
        pytest.skip("Prawdziwa współbieżność wymaga PostgreSQL (docker compose).")

    b12 = make_desk("B-12")
    users = [make_user("p1"), make_user("p2")]
    barrier = threading.Barrier(len(users))
    results = []

    def book(user):
        barrier.wait()
        try:
            create_reservation(user, b12, TEST_DAY, NINE_THIRTY)
            results.append("ok")
        except BookingError as error:
            results.append(str(error))
        finally:
            connection.close()

    threads = [threading.Thread(target=book, args=[user]) for user in users]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert results.count("ok") == 1
    assert any("właśnie zajęte" in result for result in results)
    assert Reservation.objects.filter(desk=b12, date=TEST_DAY).count() == 1
