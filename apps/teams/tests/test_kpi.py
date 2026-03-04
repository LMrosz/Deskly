import datetime

import pytest
from django.utils import timezone

from apps.reports.kpi import Ratio
from apps.reservations.models import Reservation, ReservationEvent
from apps.reservations.tests.factories import make_desk, make_reservation, make_user
from apps.teams.kpi import team_days_with_quorum
from apps.teams.models import TeamDay

from .factories import make_team


def check_in(user, date):
    reservation = make_reservation(user=user, desk=make_desk(f"D-{user.username}{date:%d}"), date=date)
    ReservationEvent.objects.create(
        reservation=reservation,
        from_status=Reservation.Status.ACTIVE,
        to_status=Reservation.Status.CONFIRMED,
        reason=ReservationEvent.Reason.CHECK_IN,
        occurred_at=timezone.make_aware(datetime.datetime.combine(date, datetime.time(9))),
    )


@pytest.mark.django_db
def test_counts_past_team_days_with_75_percent_presence(set_now):
    members = [make_user(f"m{n}") for n in range(4)]
    team = make_team(members=members)
    good, bad, future = (datetime.date(2026, 11, d) for d in (17, 18, 25))
    for day in (good, bad, future):
        TeamDay.objects.create(team=team, date=day)
    for member in members[:3]:
        check_in(member, good)  # 3 z 4 = 75%
    for member in members[:2]:
        check_in(member, bad)  # 2 z 4 = 50%
    make_team("Pusty")  # zespół bez członków nie wchodzi do wyniku
    TeamDay.objects.create(team=TeamDay.objects.get(date=good).team.__class__.objects.get(name="Pusty"), date=good)
    set_now(2026, 11, 20, 12, 0)

    assert team_days_with_quorum(datetime.date(2026, 11, 1), datetime.date(2026, 11, 30)) == Ratio(1, 2)
