import datetime

import pytest
from django.utils import timezone

from apps.reservations.models import Reservation, ReservationEvent
from apps.reservations.tests.factories import make_desk, make_reservation, make_user
from apps.teams.models import TeamDay
from apps.teams.selectors import MemberPresence, team_day_presence

from .factories import make_team


@pytest.mark.django_db
def test_presence_of_each_member():
    present, booked, absent = make_user("a"), make_user("b"), make_user("c")
    team = make_team(members=[present, booked, absent])
    day = TeamDay.objects.create(team=team, date=datetime.date(2026, 11, 17))
    confirmed = make_reservation(
        user=present, desk=make_desk("B-1"), status=Reservation.Status.CONFIRMED
    )
    ReservationEvent.objects.create(
        reservation=confirmed,
        from_status=Reservation.Status.ACTIVE,
        to_status=Reservation.Status.CONFIRMED,
        reason=ReservationEvent.Reason.CHECK_IN,
        occurred_at=timezone.make_aware(datetime.datetime(2026, 11, 17, 9, 0)),
    )
    make_reservation(user=booked, desk=make_desk("B-2"))

    states = {p.member.username: (p.state, str(p.desk)) for p in team_day_presence(day)}

    assert states == {
        "a": (MemberPresence.PRESENT, "B-1"),
        "b": (MemberPresence.BOOKED, "B-2"),
        "c": (MemberPresence.ABSENT, "None"),
    }
