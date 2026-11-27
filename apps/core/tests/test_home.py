import datetime

import pytest
from django.urls import reverse

from apps.reservations.tests.factories import make_desk, make_reservation


@pytest.mark.django_db
def test_home_shows_next_reservation_with_deadline(employee_client, employee, set_now):
    set_now(2026, 11, 17, 7, 0)
    make_reservation(user=employee, desk=make_desk("A-01"), date=datetime.date(2026, 11, 17), arrival_time=datetime.time(9, 0))

    content = employee_client.get(reverse("core:home")).content.decode()

    assert "<strong>A-01</strong>" in content
    assert "Potwierdź obecność do 10:00" in content


@pytest.mark.django_db
def test_home_without_reservation_offers_booking(employee_client, set_now):
    set_now(2026, 11, 17, 7, 0)

    content = employee_client.get(reverse("core:home")).content.decode()

    assert "Nie masz zaplanowanych rezerwacji." in content
    assert reverse("reservations:new") in content
