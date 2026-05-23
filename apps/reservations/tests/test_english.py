"""Strony pracownika po przełączeniu na angielski."""

import pytest
from django.urls import reverse

from .factories import make_desk


@pytest.fixture
def english_client(employee_client):
    employee_client.cookies["django_language"] = "en"
    return employee_client


@pytest.mark.django_db
def test_my_bookings_in_english(english_client):
    content = english_client.get(reverse("reservations:mine")).content.decode()

    assert "You have no upcoming bookings." in content
    assert ">Confirm by<" in content


@pytest.mark.django_db
def test_scan_page_in_english(english_client):
    desk = make_desk("B-12")

    content = english_client.get(desk.get_scan_url()).content.decode()

    assert "Desk B-12" in content
    assert "confirm" in content


@pytest.mark.django_db
def test_booking_error_in_english(english_client, set_now):
    import datetime

    from django.contrib.messages import get_messages

    desk = make_desk("B-12")
    set_now(2026, 11, 10, 12, 0)

    response = english_client.post(
        reverse("reservations:create"),
        {"desk": desk.code, "date": "2026-12-31", "arrival_time": "09:00"},
    )

    assert [str(m) for m in get_messages(response.wsgi_request)] == [
        "Bookings are possible at most 14 days ahead."
    ]


@pytest.mark.django_db
def test_booking_status_in_english(english_client, employee, set_now):
    from .factories import make_reservation

    make_reservation(user=employee)
    set_now(2026, 11, 10, 12, 0)

    content = english_client.get(reverse("reservations:mine")).content.decode()

    assert "active" in content
    assert "aktywna" not in content
