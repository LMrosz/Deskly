import datetime

import pytest
from django.urls import reverse

from apps.reservations.tests.factories import make_user
from apps.teams.models import TeamDay

from .factories import make_team


@pytest.fixture
def team(db):
    return make_team(members=[make_user("p1", first_name="Kasia")])


@pytest.fixture
def lead_client(client, team):
    client.force_login(team.lead)
    return client


@pytest.mark.django_db
def test_overview_requires_team_lead(employee_client):
    assert employee_client.get(reverse("teams:overview")).status_code == 403


def test_lead_plans_team_day(lead_client, team, set_now):
    set_now(2026, 11, 10, 12, 0)

    response = lead_client.post(
        reverse("teams:plan_day", args=[team.pk]),
        {f"team-{team.pk}-date": "2026-11-17", f"team-{team.pk}-note": "Sprint"},
    )

    assert response.status_code == 302
    assert TeamDay.objects.get().date == datetime.date(2026, 11, 17)
    content = lead_client.get(reverse("teams:overview")).content.decode()
    assert "17.11.2026" in content


def test_planning_error_is_shown(lead_client, team, set_now):
    set_now(2026, 11, 10, 12, 0)

    response = lead_client.post(
        reverse("teams:plan_day", args=[team.pk]),
        {f"team-{team.pk}-date": "2026-11-14"},
        follow=True,
    )

    assert "dzień roboczy" in response.content.decode()


def test_lead_cannot_plan_for_other_team(lead_client, set_now):
    other = make_team("Frontend")

    response = lead_client.post(
        reverse("teams:plan_day", args=[other.pk]),
        {f"team-{other.pk}-date": "2026-11-17"},
    )

    assert response.status_code == 404


def test_day_detail_lists_members(lead_client, team):
    day = TeamDay.objects.create(team=team, date=datetime.date(2026, 11, 17))

    content = lead_client.get(reverse("teams:day", args=[day.pk])).content.decode()

    assert "Kasia" in content
    assert "brak rezerwacji" in content


def test_overview_shows_recent_team_days_result(lead_client, team, set_now):
    TeamDay.objects.create(team=team, date=datetime.date(2026, 11, 17))
    set_now(2026, 11, 20, 12, 0)

    content = lead_client.get(reverse("teams:overview")).content.decode()

    assert "co najmniej 75" in content
    assert "0,0% (0 z 1)" in content


def test_day_detail_in_english(lead_client, team):
    lead_client.cookies["django_language"] = "en"
    day = TeamDay.objects.create(team=team, date=datetime.date(2026, 11, 17))

    content = lead_client.get(reverse("teams:day", args=[day.pk])).content.decode()

    assert "no booking" in content
    assert "Back to teams" in content
