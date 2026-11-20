import datetime

import pytest
from django.urls import reverse

from .factories import make_desk, make_reservation

DAY = datetime.date(2026, 11, 18)


@pytest.fixture
def morning(set_now):
    set_now(2026, 11, 17, 8, 0)


@pytest.mark.django_db
def test_list_warns_about_existing_booking(employee_client, employee, morning):
    make_desk("A-02")
    make_reservation(user=employee, desk=make_desk("A-01"), date=DAY)

    content = employee_client.get(reverse("reservations:new"), {"date": DAY.isoformat()}).content.decode()

    assert "Masz już na ten dzień stanowisko A-01" in content
    assert 'aria-label="Zarezerwuj A-02"' in content


@pytest.mark.django_db
def test_map_shows_own_desk_details(employee_client, employee, morning):
    desk = make_desk("A-01")
    make_reservation(user=employee, desk=desk, date=DAY, arrival_time=datetime.time(8, 30))

    content = employee_client.get(reverse("reservations:map"), {"date": DAY.isoformat(), "desk": "A-01"}).content.decode()

    assert "To Twoja rezerwacja, przyjście 08:30" in content
    assert "nie można zarezerwować" not in content


@pytest.mark.django_db
def test_empty_reservations_offer_booking(employee_client, morning):
    content = employee_client.get(reverse("reservations:mine")).content.decode()

    assert f'href="{reverse("reservations:new")}"' in content


@pytest.mark.django_db
def test_desk_page_links_to_booking_this_desk(employee_client, morning):
    desk = make_desk("A-01")

    content = employee_client.get(desk.get_absolute_url()).content.decode()

    assert "desk=A-01" in content
    assert reverse("desks:layout") not in content
