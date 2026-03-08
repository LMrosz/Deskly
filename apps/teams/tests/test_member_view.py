import datetime

import pytest
from django.urls import reverse

from apps.reservations.tests.factories import make_reservation
from apps.teams.models import TeamDay

from .factories import make_team


@pytest.mark.django_db
def test_member_sees_team_days_with_booking_link(employee, employee_client, set_now):
    team = make_team(members=[employee])
    TeamDay.objects.create(team=team, date=datetime.date(2026, 11, 17), note="Sprint")
    TeamDay.objects.create(team=team, date=datetime.date(2026, 11, 19))
    make_reservation(user=employee, date=datetime.date(2026, 11, 19))
    set_now(2026, 11, 10, 12, 0)

    content = employee_client.get(reverse("reservations:mine")).content.decode()

    assert "Backend: Sprint" in content
    assert "?date=2026-11-17" in content
    assert "?date=2026-11-19" not in content
    assert "(masz rezerwację)" in content
