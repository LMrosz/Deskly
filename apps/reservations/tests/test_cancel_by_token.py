import datetime

import pytest
from django.urls import reverse

from apps.reservations.models import Reservation
from apps.reservations.tokens import make_cancel_token

from .factories import make_desk, make_reservation


@pytest.fixture
def reservation():
    return make_reservation(
        desk=make_desk("B-12"),
        date=datetime.date(2026, 11, 17),
        arrival_time=datetime.time(9, 0),
    )


def url(reservation):
    return reverse("reservations:cancel_by_token", args=[make_cancel_token(reservation)])


@pytest.mark.django_db
def test_opening_link_does_not_cancel(client, reservation, set_now):
    set_now(2026, 11, 16, 18, 0)

    response = client.get(url(reservation))

    reservation.refresh_from_db()
    assert "Anulować rezerwację?" in response.content.decode()
    assert reservation.status == Reservation.Status.ACTIVE


@pytest.mark.django_db
def test_confirming_cancels_without_login(client, reservation, set_now):
    """Anulowanie z przypomnienia w 2 dotknięciach: link + przycisk."""
    set_now(2026, 11, 16, 18, 0)

    response = client.post(url(reservation))

    reservation.refresh_from_db()
    assert "Rezerwacja anulowana" in response.content.decode()
    assert reservation.status == Reservation.Status.CANCELLED_ON_TIME


@pytest.mark.django_db
def test_link_stops_working_after_deadline(client, reservation, set_now):
    set_now(2026, 11, 17, 10, 0)

    response = client.post(url(reservation))

    reservation.refresh_from_db()
    assert "Nie można anulować" in response.content.decode()
    assert reservation.status == Reservation.Status.ACTIVE


@pytest.mark.django_db
def test_forged_token_returns_404(client):
    response = client.get(reverse("reservations:cancel_by_token", args=["forged"]))

    assert response.status_code == 404
