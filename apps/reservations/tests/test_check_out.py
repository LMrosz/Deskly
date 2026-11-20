import datetime

import pytest
from django.urls import reverse

from apps.reservations.exceptions import CheckOutError
from apps.reservations.models import Reservation, ReservationEvent
from apps.reservations.selectors import free_desks
from apps.reservations.services import check_in, check_out

from .factories import make_reservation

TEST_DAY = datetime.date(2026, 11, 17)


@pytest.fixture
def checked_in(set_now):
    reservation = make_reservation(date=TEST_DAY, arrival_time=datetime.time(9, 0))
    set_now(2026, 11, 17, 8, 50)
    return check_in(reservation.user, reservation.desk)


@pytest.mark.django_db
def test_check_out_frees_the_desk_for_the_rest_of_the_day(set_now, checked_in):
    set_now(2026, 11, 17, 13, 0)

    reservation = check_out(checked_in)

    assert reservation.status == Reservation.Status.CHECKED_OUT
    assert reservation.checked_out_at is not None
    assert free_desks(TEST_DAY).filter(pk=reservation.desk_id).exists()
    assert reservation.events.filter(reason=ReservationEvent.Reason.CHECK_OUT).exists()


@pytest.mark.django_db
def test_cannot_check_out_without_check_in(set_now):
    reservation = make_reservation(date=TEST_DAY, arrival_time=datetime.time(9, 0))
    set_now(2026, 11, 17, 8, 0)

    with pytest.raises(CheckOutError):
        check_out(reservation)


@pytest.mark.django_db
def test_cannot_check_out_on_another_day(set_now, checked_in):
    set_now(2026, 11, 18, 9, 0)

    with pytest.raises(CheckOutError):
        check_out(checked_in)


@pytest.mark.django_db
def test_button_shown_after_check_in_and_works(client, set_now, checked_in):
    client.force_login(checked_in.user)
    set_now(2026, 11, 17, 12, 0)

    page = client.get(reverse("reservations:mine")).content.decode()
    assert reverse("reservations:check_out", args=[checked_in.pk]) in page

    response = client.post(reverse("reservations:check_out", args=[checked_in.pk]), follow=True)

    assert "Zwolniono stanowisko" in response.content.decode()
    checked_in.refresh_from_db()
    assert checked_in.status == Reservation.Status.CHECKED_OUT


@pytest.mark.django_db
def test_someone_else_cannot_check_out(client, set_now, checked_in, employee):
    client.force_login(employee)

    assert client.post(reverse("reservations:check_out", args=[checked_in.pk])).status_code == 404
