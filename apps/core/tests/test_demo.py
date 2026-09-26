import pytest
from django.core.management import CommandError, call_command

from apps.accounts.models import User
from apps.core.demo import DemoConfig, seed_demo
from apps.desks.models import Desk, Zone

SMALL = dict(desks=10, users=14, zones=2, history_days=10, upcoming_days=3)


@pytest.fixture
def seeded(db, set_now):
    set_now(2026, 12, 2, 12, 0)
    return seed_demo(DemoConfig(**SMALL))


def test_creates_desks_in_zones_and_users(seeded):
    assert Zone.objects.count() == 2
    assert Desk.objects.count() == 10
    assert set(Desk.objects.values_list("code", flat=True)) >= {"A-01", "B-05"}
    assert User.objects.filter(role=User.Role.OFFICE_MANAGER).count() == 1
    assert User.objects.filter(role=User.Role.MANAGEMENT).count() == 1
    assert User.objects.get(username="demo-p001").check_password("deskly-demo")


def test_refuses_to_seed_twice(seeded):
    with pytest.raises(CommandError, match="pustej bazy"):
        call_command("seed_demo", desks=5, users=5)



def test_history_has_complete_event_log(seeded):
    from apps.reservations.models import Reservation, ReservationEvent

    reservations = Reservation.objects.filter(date__lt="2026-12-02")
    assert reservations.exists()
    assert not reservations.filter(status=Reservation.Status.ACTIVE).filter(
        date__lt="2026-12-02"
    ).exists()
    for reservation in reservations:
        reasons = list(reservation.events.order_by("occurred_at").values_list("reason", flat=True))
        assert reasons[0] == ReservationEvent.Reason.CREATED
        assert len(reasons) == 2


def test_history_gives_sensible_kpi(seeded):
    import datetime

    from apps.reports.kpi import build_report

    report = build_report(datetime.date(2026, 11, 1), datetime.date(2026, 12, 1))

    everything = report.rows[0]
    assert everything.unused.denominator > 0
    assert 0 < everything.unused.percent < 40



@pytest.mark.django_db
def test_some_released_desks_are_taken_over(set_now):
    import datetime

    from apps.reports.kpi import recovered_capacity, working_days

    set_now(2026, 12, 2, 12, 0)
    seed_demo(DemoConfig(desks=20, users=30, zones=2, history_days=30, upcoming_days=0))

    ratio = recovered_capacity(
        working_days(datetime.date(2026, 11, 1), datetime.date(2026, 12, 1))
    )
    assert 0 < ratio.numerator < ratio.denominator



def test_teams_with_weekly_team_days(seeded):
    from apps.teams.models import Team, TeamDay

    team = Team.objects.get()
    assert team.members.count() == 8
    assert team.lead.role == User.Role.TEAM_LEAD
    assert TeamDay.objects.filter(team=team).count() >= 2



@pytest.mark.django_db
def test_most_team_days_reach_quorum(set_now):
    import datetime

    from apps.teams.kpi import team_days_with_quorum

    set_now(2026, 12, 2, 12, 0)
    seed_demo(DemoConfig(desks=40, users=48, zones=2, history_days=42, upcoming_days=0))

    ratio = team_days_with_quorum(datetime.date(2026, 10, 1), datetime.date(2026, 12, 1))
    assert ratio.denominator > 0
    assert ratio.percent >= 50



def test_faults_mostly_resolved_with_one_open(seeded):
    from apps.maintenance.models import FaultReport

    assert FaultReport.objects.filter(status=FaultReport.Status.NEW).count() == 1
    assert FaultReport.objects.filter(status=FaultReport.Status.RESOLVED).exists()



def test_upcoming_reservations_are_active(seeded):
    from apps.reservations.models import Reservation

    upcoming = Reservation.objects.filter(date__gt="2026-12-02")
    assert upcoming.exists()
    assert set(upcoming.values_list("status", flat=True)) == {Reservation.Status.ACTIVE}
    assert upcoming.filter(user__username="demo-p001").exists()



def test_names_match_grammatical_gender(seeded):
    from apps.core.demo import NAMES

    for user in User.objects.filter(username__startswith="demo-p"):
        group = next(g for g in NAMES if user.first_name in g[0])
        assert user.last_name in group[1]



def test_demo_desks_are_grouped_in_islands():
    from apps.core.demo import _island_position

    first_island = {_island_position(n)[:2] for n in range(4)}
    assert first_island == {(0, 0), (1, 0), (0, 1), (1, 1)}
    assert _island_position(4)[:2] == (3, 0)
    assert _island_position(12) == (0, 3, 90)
    positions = [_island_position(n)[:2] for n in range(40)]
    assert len(set(positions)) == 40



@pytest.mark.django_db
def test_unreliable_people_miss_more_reservations(set_now, monkeypatch):
    from apps.core import demo_patterns
    from apps.reservations.models import Reservation

    set_now(2026, 12, 2, 12, 0)
    original = demo_patterns.assign_habits
    seen = {}

    def remember(*args):
        seen.update(original(*args))
        return seen

    monkeypatch.setattr(demo_patterns, "assign_habits", remember)
    seed_demo(DemoConfig(desks=30, users=40, zones=2, history_days=40, upcoming_days=0))

    def released_share(persona):
        ids = [pk for pk, habit in seen.items() if habit.persona == persona]
        past = Reservation.objects.filter(user_id__in=ids, date__lt="2026-12-02")
        return past.filter(status=Reservation.Status.RELEASED).count() / max(1, past.count())

    assert released_share("unreliable") > 2 * released_share("reliable")


def test_no_show_grows_on_friday_and_with_lead_time():
    import datetime

    from apps.core.demo_patterns import Habit, no_show_probability

    habit = Habit("x", 0.1, 0.0, 1.0, False, 0)
    wednesday, friday = datetime.date(2026, 12, 2), datetime.date(2026, 12, 4)

    assert no_show_probability(habit, friday, 1) > no_show_probability(habit, wednesday, 1)
    assert no_show_probability(habit, wednesday, 10) > no_show_probability(habit, wednesday, 1)



def test_worn_and_busy_desks_fail_more_often():
    import datetime
    import random

    from apps.core.demo_patterns import simulate_wear
    from types import SimpleNamespace

    desks = [SimpleNamespace(pk=n) for n in range(40)]
    days = [datetime.date(2026, 1, 1) + datetime.timedelta(days=n) for n in range(400)]
    fragility = {d.pk: (4.0 if d.pk < 10 else 0.7) for d in desks}
    busy = {d.pk for d in desks if d.pk % 2}
    uses_by_day = {day: busy for day in days}

    faults = simulate_wear(random.Random(1), days, desks, uses_by_day, fragility)

    def count(selector):
        return sum(1 for _, desk in faults if selector(desk.pk))

    assert count(lambda pk: pk < 10) > 2 * count(lambda pk: 10 <= pk < 20)
    assert count(lambda pk: pk >= 10 and pk % 2) > count(lambda pk: pk >= 10 and not pk % 2)
