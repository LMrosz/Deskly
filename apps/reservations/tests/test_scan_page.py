import datetime

import pytest

from apps.desks.models import Desk
from apps.reservations.services import check_in, check_out

from .factories import make_desk, make_reservation

TEST_DAY = datetime.date(2026, 11, 17)
BUTTON = "Potwierdzam obecność"


@pytest.fixture
def morning(set_now):
    set_now(2026, 11, 17, 8, 50)


@pytest.fixture
def b12(db):
    return make_desk("B-12")


def booked(user, desk):
    return make_reservation(user=user, desk=desk, date=TEST_DAY, arrival_time=datetime.time(9, 30))


def page(client, desk):
    return client.get(desk.get_scan_url()).content.decode()


def test_no_reservation_offers_booking_this_desk(employee_client, morning, b12):
    content = page(employee_client, b12)

    assert BUTTON not in content
    assert "Zarezerwuj to stanowisko na dziś" in content
    assert "desk=B-12" in content


def test_no_reservation_and_desk_taken_points_to_free_desks(employee_client, morning, b12):
    from .factories import make_user

    booked(make_user("other"), b12)

    content = page(employee_client, b12)

    assert BUTTON not in content and "Zarezerwuj to stanowisko" not in content
    assert "Znajdź wolne stanowisko" in content


def test_active_reservation_elsewhere_still_offers_button_with_hint(employee_client, employee, morning, b12):
    booked(employee, make_desk("A-01"))

    content = page(employee_client, b12)

    assert BUTTON in content
    assert "A-01" in content


def test_after_check_in_shows_time_instead_of_button(employee_client, employee, morning, b12):
    reservation = booked(employee, b12)
    check_in(employee, b12)

    content = page(employee_client, b12)

    assert BUTTON not in content
    assert "potwierdzono o 08:50" in content


def test_after_check_out_says_desk_was_freed(employee_client, employee, morning, b12, set_now):
    reservation = booked(employee, b12)
    check_in(employee, b12)
    set_now(2026, 11, 17, 13, 0)
    check_out(reservation)

    content = page(employee_client, b12)

    assert BUTTON not in content
    assert "zwolnione o 13:00" in content


def test_out_of_order_desk_has_no_button(employee_client, employee, morning, b12):
    booked(employee, b12)
    Desk.objects.filter(pk=b12.pk).update(status=Desk.Status.OUT_OF_ORDER)

    content = page(employee_client, b12)

    assert BUTTON not in content
    assert "niedostępne" in content
