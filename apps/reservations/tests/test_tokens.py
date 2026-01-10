import pytest

from apps.reservations.tokens import make_cancel_token, read_cancel_token

from .factories import make_reservation


@pytest.mark.django_db
def test_token_round_trip():
    reservation = make_reservation()

    token = make_cancel_token(reservation)

    assert read_cancel_token(token) == (reservation.pk, reservation.user_id)


@pytest.mark.django_db
def test_tampered_token_is_rejected():
    token = make_cancel_token(make_reservation())

    assert read_cancel_token(token[:-2] + "xx") is None


def test_garbage_token_is_rejected():
    assert read_cancel_token("not-a-token") is None
