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


@pytest.mark.django_db
def test_team_can_have_one_team_day_per_date():
    import datetime

    from django.db import IntegrityError

    from apps.teams.models import TeamDay

    team = make_team()
    day = TeamDay.objects.create(team=team, date=datetime.date(2026, 11, 17))

    assert str(day) == "Backend – 17.11.2026"
    with pytest.raises(IntegrityError):
        TeamDay.objects.create(team=team, date=datetime.date(2026, 11, 17))
