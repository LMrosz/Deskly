import datetime

import pytest
from django.urls import reverse

from apps.reservations.models import Reservation

from .factories import make_desk, make_reservation

TEST_DAY = datetime.date(2026, 11, 17)


@pytest.fixture
def my_b12(employee):
    return make_reservation(
        user=employee,
        desk=make_desk("B-12"),
        date=TEST_DAY,
        arrival_time=datetime.time(9, 30),
    )


def check_in_url(desk):
    return reverse("reservations:check_in", args=[desk.qr_token])


@pytest.mark.django_db
def test_scan_page_offers_confirmation_button(employee_client, my_b12):
    response = employee_client.get(my_b12.desk.get_scan_url())

    content = response.content.decode()
    assert "Potwierdzam obecność" in content
    assert check_in_url(my_b12.desk) in content


@pytest.mark.django_db
def test_scan_requires_login_and_returns_to_scan(client, my_b12):
    response = client.get(my_b12.desk.get_scan_url())

    assert response.status_code == 302
    assert "next=" in response.url


@pytest.mark.django_db
def test_posting_check_in_confirms_reservation(employee_client, my_b12, set_now):
    set_now(2026, 11, 17, 9, 47)

    response = employee_client.post(check_in_url(my_b12.desk), follow=True)

    my_b12.refresh_from_db()
    assert my_b12.status == Reservation.Status.CONFIRMED
    assert "Potwierdzono obecność przy stanowisku B-12 o 09:47" in response.content.decode()


@pytest.mark.django_db
def test_rejected_check_in_shows_reason(employee_client, my_b12, set_now):
    set_now(2026, 11, 16, 9, 47)

    response = employee_client.post(check_in_url(my_b12.desk), follow=True)

    assert "tylko w dniu rezerwacji" in response.content.decode()


def test_check_in_rejects_get(employee_client):
    response = employee_client.get(
        reverse("reservations:check_in", args=["00000000-0000-0000-0000-000000000000"])
    )

    assert response.status_code == 405
