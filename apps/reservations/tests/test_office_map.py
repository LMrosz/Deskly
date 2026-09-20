import datetime

import pytest
from django.urls import reverse

from apps.desks.models import Desk, Zone
from apps.reservations.selectors import MapState

from .factories import make_desk, make_reservation, make_user

DAY = datetime.date(2026, 11, 17)


def states(response):
    return {item.desk.code: item.state for item in response.context["desks"]}


def get_map(client, **params):
    return client.get(reverse("reservations:map"), {"date": DAY.isoformat(), **params})


@pytest.mark.django_db
def test_map_shows_state_of_every_desk(employee_client, employee):
    make_desk("A-1")
    taken, mine = make_desk("A-2"), make_desk("A-3")
    make_desk("A-4", status=Desk.Status.OUT_OF_ORDER)
    make_reservation(user=make_user("other"), desk=taken, date=DAY)
    make_reservation(user=employee, desk=mine, date=DAY)

    response = get_map(employee_client)

    assert states(response) == {
        "A-1": MapState.FREE, "A-2": MapState.TAKEN,
        "A-3": MapState.MINE, "A-4": MapState.OUT_OF_ORDER,
    }
    assert response.content.decode().count("<rect") == 4


@pytest.mark.django_db
def test_cancelled_reservation_leaves_desk_free(employee_client):
    desk = make_desk("A-1")
    make_reservation(desk=desk, date=DAY, status="cancelled_on_time")

    assert states(get_map(employee_client)) == {"A-1": MapState.FREE}


@pytest.mark.django_db
def test_map_shows_one_zone_at_a_time(employee_client):
    first, second = Zone.objects.create(name="A"), Zone.objects.create(name="B")
    make_desk("A-1", zone=first)
    make_desk("B-1", zone=second)
    make_desk("X-1")

    assert set(states(get_map(employee_client))) == {"A-1"}
    assert set(states(get_map(employee_client, zone=second.pk))) == {"B-1"}
    assert set(states(get_map(employee_client, zone="none"))) == {"X-1"}
    assert set(states(get_map(employee_client, zone="999"))) == {"A-1"}


def test_map_requires_login(client):
    response = client.get(reverse("reservations:map"))

    assert response.status_code == 302



@pytest.mark.django_db
def test_free_desks_link_to_booking_form(employee_client):
    make_desk("A-1")
    taken = make_desk("A-2")
    make_reservation(desk=taken, date=DAY)

    content = get_map(employee_client).content.decode()

    assert "desk=A-1#booking" in content
    assert "desk=A-2#booking" not in content


@pytest.mark.django_db
def test_selected_free_desk_shows_booking_form(employee_client, employee, set_now):
    set_now(2026, 11, 16, 12, 0)
    make_desk("A-1")

    response = get_map(employee_client, desk="A-1")

    assert response.context["selected"].desk.code == "A-1"
    content = response.content.decode()
    assert reverse("reservations:create") in content
    assert 'name="arrival_time"' in content

    employee_client.post(
        reverse("reservations:create"), {"desk": "A-1", "date": DAY.isoformat(), "arrival_time": "09:00"}
    )
    assert states(get_map(employee_client)) == {"A-1": MapState.MINE}


@pytest.mark.django_db
def test_selected_taken_desk_cannot_be_booked(employee_client):
    taken = make_desk("A-1")
    make_reservation(desk=taken, date=DAY)

    content = get_map(employee_client, desk="A-1").content.decode()

    assert reverse("reservations:create") not in content



@pytest.mark.django_db
def test_only_teammates_are_shown_by_name(employee_client, employee):
    from apps.teams.models import Team

    lead = make_user("lead", first_name="Ola", last_name="Nowak")
    mate = make_user("mate", first_name="Jan", last_name="Kowalski")
    stranger = make_user("stranger", first_name="Ewa", last_name="Zielińska")
    team = Team.objects.create(name="Front", lead=lead)
    team.members.add(employee, mate)
    for user, code in ((lead, "A-1"), (mate, "A-2"), (stranger, "A-3")):
        make_reservation(user=user, desk=make_desk(code), date=DAY)

    response = get_map(employee_client)

    assert states(response) == {"A-1": MapState.TEAMMATE, "A-2": MapState.TEAMMATE, "A-3": MapState.TAKEN}
    content = response.content.decode()
    assert "Jan K." in content and "Ola N." in content
    assert "Ewa" not in content and "Zieli" not in content



@pytest.mark.django_db
def test_booking_page_and_map_link_to_each_other(employee_client):
    listing = employee_client.get(reverse("reservations:new"), {"date": DAY.isoformat()}).content.decode()
    plan = get_map(employee_client).content.decode()

    assert f'{reverse("reservations:map")}?date={DAY.isoformat()}' in listing
    assert f'{reverse("reservations:new")}?date={DAY.isoformat()}' in plan
