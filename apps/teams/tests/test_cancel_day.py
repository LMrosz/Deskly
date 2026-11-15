import datetime

import pytest
from django.core import mail
from django.urls import reverse

from apps.teams.exceptions import TeamDayAlreadyPast
from apps.teams.models import TeamDay
from apps.teams.services import cancel_team_day

from .factories import make_team


@pytest.fixture
def planned(db, set_now, settings):
    settings.CELERY_TASK_ALWAYS_EAGER = True
    set_now(2026, 11, 16, 12, 0)
    from apps.reservations.tests.factories import make_user

    team = make_team(members=[make_user("m1", email="m1@example.com"), make_user("m2", email="m2@example.com")])
    return TeamDay.objects.create(team=team, date=datetime.date(2026, 11, 18))


def test_lead_cancels_upcoming_day_and_members_get_email(client, planned, django_capture_on_commit_callbacks):
    client.force_login(planned.team.lead)
    page = client.get(reverse("teams:day", args=[planned.pk])).content.decode()
    assert 'data-confirm="cancel-team-day"' in page

    with django_capture_on_commit_callbacks(execute=True):
        response = client.post(reverse("teams:cancel_day", args=[planned.pk]), follow=True)

    assert not TeamDay.objects.exists()
    assert "Odwołano dzień zespołowy 18.11.2026" in response.content.decode()
    assert len(mail.outbox) == 2
    assert "Odwołany dzień zespołowy" in mail.outbox[0].subject


def test_past_day_cannot_be_cancelled(planned, set_now):
    set_now(2026, 11, 19, 9, 0)

    with pytest.raises(TeamDayAlreadyPast):
        cancel_team_day(planned)


def test_other_leads_cannot_cancel(client, planned):
    other = make_team(name="Frontend")
    client.force_login(other.lead)

    assert client.post(reverse("teams:cancel_day", args=[planned.pk])).status_code == 404
    assert TeamDay.objects.exists()
