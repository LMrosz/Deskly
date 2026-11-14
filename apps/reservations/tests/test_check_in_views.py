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
def test_scan_page_offers_confirmation_button(employee_client, my_b12, set_now):
    set_now(2026, 11, 17, 8, 50)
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


@pytest.mark.django_db
def test_scanning_other_free_desk_offers_move(employee_client, my_b12, set_now):
    b14 = make_desk("B-14")
    set_now(2026, 11, 17, 9, 40)

    response = employee_client.post(check_in_url(b14))

    content = response.content.decode()
    my_b12.refresh_from_db()
    assert "Przenieś rezerwację na B-14" in content
    assert my_b12.status == Reservation.Status.ACTIVE
    assert my_b12.desk.code == "B-12"


@pytest.mark.django_db
def test_accepting_move_checks_in_at_scanned_desk(employee_client, my_b12, set_now):
    b14 = make_desk("B-14")
    set_now(2026, 11, 17, 9, 40)

    employee_client.post(reverse("reservations:move_and_check_in", args=[b14.qr_token]))

    my_b12.refresh_from_db()
    assert my_b12.desk == b14
    assert my_b12.status == Reservation.Status.CONFIRMED


@pytest.mark.django_db
def test_scanning_other_taken_desk_does_not_offer_move(
    employee_client, my_b12, set_now
):
    from .factories import make_user

    b14 = make_desk("B-14")
    make_reservation(user=make_user("p2"), desk=b14, date=TEST_DAY)
    set_now(2026, 11, 17, 9, 40)

    response = employee_client.post(check_in_url(b14))

    content = response.content.decode()
    assert "Przenieś rezerwację" not in content
    assert "jest zajęte" in content


@pytest.mark.django_db
def test_late_scan_shows_release_and_free_desks(employee_client, my_b12, set_now):
    """Kryterium WF-02, wyjątek „po zwolnieniu”."""
    make_desk("B-14")
    set_now(2026, 11, 17, 10, 35)

    response = employee_client.post(check_in_url(my_b12.desk), follow=True)

    content = response.content.decode()
    assert "zwolniona o 10:30" in content
    assert "Wolne stanowiska" in content
    assert "<strong>B-14</strong>" in content


@pytest.mark.django_db
def test_my_reservations_shows_check_in_time(employee_client, my_b12, set_now):
    set_now(2026, 11, 17, 9, 47)
    employee_client.post(check_in_url(my_b12.desk))

    response = employee_client.get(reverse("reservations:mine"))

    assert "potwierdzona" in response.content.decode()
    assert "(09:47)" in response.content.decode()
