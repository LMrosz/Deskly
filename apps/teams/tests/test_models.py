import pytest

from apps.reservations.tests.factories import make_user

from .factories import make_team


@pytest.mark.django_db
def test_team_has_lead_and_members():
    members = [make_user("p1"), make_user("p2")]

    team = make_team(members=members)

    assert str(team) == "Backend"
    assert set(team.members.all()) == set(members)
    assert list(team.lead.led_teams.all()) == [team]
