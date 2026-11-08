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


@pytest.mark.django_db
def test_new_reservation_lists_only_free_desks(employee_client, booking_day):
    make_reservation(desk=make_desk("B-12"), date=datetime.date(2026, 11, 17))
    make_desk("B-14")

    response = employee_client.get(reverse("reservations:new"), {"date": "2026-11-17"})

    content = response.content.decode()
    assert response.status_code == 200
    assert "<strong>B-14</strong>" in content
    assert "<strong>B-12</strong>" not in content


@pytest.mark.django_db
def test_new_reservation_defaults_to_today(employee_client, booking_day):
    response = employee_client.get(reverse("reservations:new"))

    assert response.context["day"] == datetime.date(2026, 11, 10)


@pytest.mark.django_db
def test_posting_reservation_creates_it_and_shows_deadline(
    employee_client, employee, booking_day
):
    make_desk("B-12")

    response = employee_client.post(
        reverse("reservations:create"),
        {"desk": "B-12", "date": "2026-11-17", "arrival_time": "09:30"},
        follow=True,
    )

    content = response.content.decode()
    assert employee.reservations.get().desk.code == "B-12"
    assert "Potwierdź obecność do 10:30" in content


@pytest.mark.django_db
def test_rejected_reservation_shows_reason(employee_client, booking_day):
    make_desk("B-12")

    response = employee_client.post(
        reverse("reservations:create"),
        {"desk": "B-12", "date": "2026-11-25", "arrival_time": "09:30"},
        follow=True,
    )

    assert "najwyżej 14 dni naprzód" in response.content.decode()


def test_create_reservation_rejects_get(employee_client):
    response = employee_client.get(reverse("reservations:create"))

    assert response.status_code == 405


@pytest.mark.django_db
def test_second_booking_on_same_day_offers_swap(employee_client, employee, booking_day):
    make_reservation(user=employee, desk=make_desk("B-07"))
    make_desk("B-12")

    response = employee_client.post(
        reverse("reservations:create"),
        {"desk": "B-12", "date": "2026-11-17", "arrival_time": "09:30"},
    )

    content = response.content.decode()
    assert "Masz już rezerwację na ten dzień" in content
    assert "Zamień na B-12" in content
    assert employee.reservations.count() == 1


@pytest.mark.django_db
def test_swap_moves_my_reservation(employee_client, employee, booking_day):
    reservation = make_reservation(user=employee, desk=make_desk("B-07"))
    make_desk("B-12")

    employee_client.post(
        reverse("reservations:swap", args=[reservation.pk]), {"desk": "B-12"}
    )

    reservation.refresh_from_db()
    assert reservation.desk.code == "B-12"


@pytest.mark.django_db
def test_cannot_swap_someone_elses_reservation(employee_client, booking_day):
    reservation = make_reservation(user=make_user("p2"), desk=make_desk("B-07"))
    make_desk("B-12")

    response = employee_client.post(
        reverse("reservations:swap", args=[reservation.pk]), {"desk": "B-12"}
    )

    reservation.refresh_from_db()
    assert response.status_code == 404
    assert reservation.desk.code == "B-07"


@pytest.mark.django_db
def test_cancel_from_list_frees_desk(employee_client, employee, booking_day):
    from apps.reservations.models import Reservation

    reservation = make_reservation(user=employee, desk=make_desk("B-12"))

    response = employee_client.post(
        reverse("reservations:cancel", args=[reservation.pk]), follow=True
    )

    reservation.refresh_from_db()
    assert reservation.status == Reservation.Status.CANCELLED_ON_TIME
    assert "Anulowano rezerwację stanowiska B-12" in response.content.decode()


@pytest.mark.django_db
def test_my_reservations_shows_cancel_button_for_active(
    employee_client, employee, booking_day
):
    reservation = make_reservation(user=employee, desk=make_desk("B-12"))

    response = employee_client.get(reverse("reservations:mine"))

    assert reverse("reservations:cancel", args=[reservation.pk]) in response.content.decode()


@pytest.mark.django_db
def test_cannot_cancel_someone_elses_reservation(employee_client, booking_day):
    reservation = make_reservation(user=make_user("p2"), desk=make_desk("B-12"))

    response = employee_client.post(reverse("reservations:cancel", args=[reservation.pk]))

    assert response.status_code == 404


@pytest.mark.django_db
def test_booking_suggests_preferred_arrival_time(employee_client, employee, booking_day):
    employee.preferred_arrival_time = datetime.time(8, 15)
    employee.save()

    response = employee_client.get(reverse("reservations:new"), {"date": "2026-11-11"})

    assert response.context["reservation_form"]["arrival_time"].value() == "08:15"


@pytest.mark.django_db
def test_booking_ignores_preferred_time_outside_allowed_hours(
    employee_client, employee, booking_day, settings
):
    employee.preferred_arrival_time = datetime.time(5, 0)
    employee.save()

    response = employee_client.get(reverse("reservations:new"), {"date": "2026-11-11"})

    assert response.context["reservation_form"]["arrival_time"].value() == settings.ARRIVAL_TIME_DEFAULT
