import datetime

import pytest

from apps.teams.exceptions import TeamDayAlreadyPlanned, TeamDayInPast, TeamDayOnWeekend
from apps.teams.services import plan_team_day

from .factories import make_team


@pytest.mark.django_db
def test_lead_plans_team_day(set_now):
    set_now(2026, 11, 10, 12, 0)

    day = plan_team_day(make_team(), datetime.date(2026, 11, 17), "  Planowanie sprintu ")

    assert day.note == "Planowanie sprintu"


@pytest.mark.django_db
@pytest.mark.parametrize(
    "date, error",
    [
        (datetime.date(2026, 11, 9), TeamDayInPast),
        (datetime.date(2026, 11, 14), TeamDayOnWeekend),
    ],
)
def test_team_day_must_be_future_working_day(set_now, date, error):
    set_now(2026, 11, 10, 12, 0)

    with pytest.raises(error):
        plan_team_day(make_team(), date)


@pytest.mark.django_db
def test_same_day_cannot_be_planned_twice(set_now):
    set_now(2026, 11, 10, 12, 0)
    team = make_team()
    plan_team_day(team, datetime.date(2026, 11, 17))

    with pytest.raises(TeamDayAlreadyPlanned):
        plan_team_day(team, datetime.date(2026, 11, 17))


@pytest.mark.django_db
def test_members_are_emailed_about_planned_day(set_now, django_capture_on_commit_callbacks):
    from django.core import mail

    from apps.reservations.tests.factories import make_user

    team = make_team(members=[make_user("p1", email="kasia@example.com"), make_user("p2")])
    set_now(2026, 11, 10, 12, 0)

    with django_capture_on_commit_callbacks(execute=True):
        plan_team_day(team, datetime.date(2026, 11, 17), "Sprint")

    assert [message.to for message in mail.outbox] == [["kasia@example.com"]]
    assert "17.11.2026" in mail.outbox[0].subject
    assert "?date=2026-11-17" in mail.outbox[0].body
