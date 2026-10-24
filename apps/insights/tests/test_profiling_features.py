import datetime

import pytest
from django.utils import timezone

from apps.desks.models import Zone
from apps.insights.profiling_features import behaviour, profiled_users, profiling_window
from apps.reservations.tests.factories import make_desk, make_reservation, make_user
from apps.teams.models import Team, TeamDay

MONDAY = datetime.date(2026, 11, 2)


def book(user, desk, day, status="confirmed", lead=2, arrival=datetime.time(9, 0)):
    created = timezone.make_aware(datetime.datetime.combine(day - datetime.timedelta(days=lead), datetime.time(12)))
    return make_reservation(user=user, desk=desk, date=day, status=status, created_at=created, arrival_time=arrival)


@pytest.mark.django_db
def test_behaviour_summarises_reservations():
    user = make_user()
    zone = Zone.objects.create(name="A")
    a, b = make_desk("A-1", zone=zone), make_desk("B-1")
    book(user, a, MONDAY, lead=4, arrival=datetime.time(8, 0))
    book(user, a, MONDAY + datetime.timedelta(days=1), status="released", arrival=datetime.time(9, 0))
    book(user, b, MONDAY + datetime.timedelta(days=4), status="cancelled_late", lead=0, arrival=datetime.time(10, 0))
    book(user, a, MONDAY + datetime.timedelta(days=7), status="active")  # jeszcze się nie odbyła
    team = Team.objects.create(name="T", lead=make_user("lead"))
    team.members.add(user)
    TeamDay.objects.create(team=team, date=MONDAY + datetime.timedelta(days=1))

    result = behaviour([user], MONDAY, MONDAY + datetime.timedelta(days=13))[user.pk]

    assert result["bookings_per_week"] == 1.5
    assert result["no_show_rate"] == pytest.approx(1 / 3)
    assert result["late_cancel_rate"] == pytest.approx(1 / 3)
    assert result["lead_days"] == 2
    assert result["monday_friday_share"] == pytest.approx(2 / 3)
    assert result["arrival_hour"] == 9
    assert result["zone_loyalty"] == pytest.approx(2 / 3)
    assert result["team_day_share"] == pytest.approx(1 / 3)


@pytest.mark.django_db
def test_people_with_few_reservations_are_skipped():
    user = make_user()
    book(user, make_desk(), MONDAY)

    assert behaviour([user], MONDAY, MONDAY) == {}


@pytest.mark.django_db
def test_objecting_and_inactive_people_are_not_profiled():
    keep = make_user("keep")
    make_user("objects", profiling_objected_at=timezone.now())
    make_user("gone", is_active=False)

    assert list(profiled_users()) == [keep]


def test_window_ends_yesterday(settings):
    settings.PROFILING_HISTORY_DAYS = 30

    start, end = profiling_window(datetime.date(2026, 12, 2))

    assert (start, end) == (datetime.date(2026, 11, 2), datetime.date(2026, 12, 1))
