import datetime

import pytest
from django.urls import reverse

from .factories import make_desk, make_reservation, make_user


@pytest.fixture
def booking_day(set_now):
    set_now(2026, 11, 10, 12, 0)


@pytest.mark.django_db
def test_my_reservations_lists_only_my_upcoming_reservations(
    employee_client, employee, booking_day
):
    make_reservation(
        user=employee,
        desk=make_desk("B-12"),
        date=datetime.date(2026, 11, 17),
        arrival_time=datetime.time(9, 30),
    )
    make_reservation(user=make_user("p2"), desk=make_desk("B-14"))

    response = employee_client.get(reverse("reservations:mine"))

    content = response.content.decode()
    assert "B-12" in content
    assert "10:30" in content
    assert "B-14" not in content


def test_my_reservations_requires_login(client):
    response = client.get(reverse("reservations:mine"))

    assert response.status_code == 302
