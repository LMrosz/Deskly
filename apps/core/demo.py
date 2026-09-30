"""Dane demonstracyjne: biuro z historią rezerwacji, usterkami i zespołami.

Wszystkie liczby pochodzą z DemoConfig – przykład z analizy (80 biurek,
120 osób) to tylko wartości domyślne.
"""

import datetime
import random
from dataclasses import dataclass

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.core import clock
from apps.desks.models import Desk, Zone
from apps.reports.kpi import working_days
from apps.reservations.models import Reservation, ReservationEvent
from apps.reservations.rules import arrival_time_choices
from apps.maintenance.kpi import next_working_day
from apps.maintenance.models import FaultReport

from . import demo_patterns as patterns
from apps.teams.models import Team, TeamDay

Status = Reservation.Status
Reason = ReservationEvent.Reason

# Jaka część pracowników chce przyjść w dany dzień tygodnia (pon.–pt.).
DEMAND = {0: 0.45, 1: 0.75, 2: 0.8, 3: 0.7, 4: 0.35}

FAULTS = [
    "Monitor nie włącza się",
    "Brak kabla HDMI",
    "Uszkodzone krzesło",
    "Nie działa stacja dokująca",
    "Lampka biurkowa nie świeci",
]

TEAM_SIZE = 8
TEAM_NAMES = ["Backend", "Frontend", "Mobile", "Dane", "QA", "DevOps", "Sprzedaż", "HR"]
# W dzień zespołowy członek zespołu przychodzi z tym prawdopodobieństwem.
TEAM_DAY_ATTENDANCE = 0.9
# Kto umówił się z zespołem, prawie zawsze potwierdza obecność.
TEAM_DAY_CHECK_IN = 0.92

# Szansa, że zwolnione stanowisko zajmie tego samego dnia ktoś inny (KPI-3).
TAKEOVER_PROBABILITY = 0.45

# Imiona i pasujące do nich formy nazwisk (polskie nazwiska odmieniają się przez rodzaj).
NAMES = [
    (["Kasia", "Ania", "Ola", "Ewa", "Magda"], ["Nowak", "Kowalska", "Wiśniewska", "Wójcik", "Kamińska", "Zając"]),
    (["Tomek", "Piotr", "Marek", "Kuba", "Paweł"], ["Nowak", "Kowalski", "Wiśniewski", "Wójcik", "Kamiński", "Zając"]),
]


@dataclass
class DemoConfig:
    desks: int = 80
    users: int = 120
    zones: int = 4
    # Modele AI potrzebują kilku miesięcy historii, żeby zobaczyć rzadkie usterki.
    history_days: int = 150
    upcoming_days: int = 7
    seed: int = 2026
    password: str = "deskly-demo"


class DemoDataExists(Exception):
    pass


def seed_demo(config):
    """Tworzy dane demonstracyjne w pustej bazie i zwraca podsumowanie liczb."""
    if Desk.objects.exists() or User.objects.filter(username__startswith="demo-").exists():
        raise DemoDataExists("Baza zawiera już stanowiska – dane demo wgrywamy do pustej bazy.")
    rng = random.Random(config.seed)
    with transaction.atomic():
        desks = _create_desks(config)
        users = _create_users(config, rng)
        habits = patterns.assign_habits(rng, users, config.zones)
        team_days = _create_teams(config, rng, users)
        history = _create_history(config, rng, desks, users, team_days, habits)
        history += _take_over_released_desks(rng, history, users)
        faults = _create_faults(config, rng, desks, users, history)
        upcoming = _create_upcoming(config, rng, desks, users)
    return {
        "stanowiska": len(desks),
        "pracownicy": len(users),
        "rezerwacje historyczne": len(history),
        "dni zespołowe": len(team_days),
        "zgłoszenia usterek": len(faults),
        "nadchodzące rezerwacje": len(upcoming),
    }


def _create_desks(config):
    zones = Zone.objects.bulk_create(
        Zone(name=f"Piętro {number}") for number in range(1, config.zones + 1)
    )
    per_zone = -(-config.desks // len(zones))  # zaokrąglenie w górę
    desks = []
    for index in range(config.desks):
        zone = zones[index // per_zone]
        x, y, rotation = _island_position(index % per_zone)
        desks.append(
            Desk(
                code=f"{chr(ord('A') + zones.index(zone))}-{index % per_zone + 1:02d}",
                zone=zone,
                description=("Monitor 27\", stacja dokująca" if index % 3 else "Strefa cicha"),
                map_x=x,
                map_y=y,
                map_rotation=rotation,
            )
        )
    return Desk.objects.bulk_create(desks)


ISLANDS_PER_ROW = 3


def _island_position(number):
    """Biurka zestawione po cztery w wyspy z przejściem między nimi;
    co drugi rząd wysp stoi bokiem, żeby plan przypominał prawdziwe biuro."""
    island, seat = divmod(number, 4)
    row, column = divmod(island, ISLANDS_PER_ROW)
    x = column * 3 + seat % 2
    y = row * 3 + seat // 2
    return x, y, 90 if row % 2 else 0


def _create_users(config, rng):
    password = make_password(config.password)  # jeden hash zamiast setek
    staff = [
        User(username="demo-admin", is_staff=True, is_superuser=True, first_name="Admin"),
        User(username="demo-zarzadca", role=User.Role.OFFICE_MANAGER, first_name="Mateusz"),
        User(username="demo-zarzad", role=User.Role.MANAGEMENT, first_name="Zarząd"),
    ]
    employees = []
    for number in range(1, config.users + 1):
        first_names, last_names = rng.choice(NAMES)
        employees.append(
            User(
                username=f"demo-p{number:03d}",
                first_name=rng.choice(first_names),
                last_name=rng.choice(last_names),
            )
        )
    for user in staff + employees:
        user.password = password
        user.email = f"{user.username}@example.com"
    User.objects.bulk_create(staff)
    return User.objects.bulk_create(employees)


def _at(day, time, minutes=0):
    moment = datetime.datetime.combine(day, time) + datetime.timedelta(minutes=minutes)
    return timezone.make_aware(moment)


def _morning_arrivals():
    return [t for t in arrival_time_choices() if t <= datetime.time(10, 0)]


def _history_days(config):
    today = clock.today()
    return working_days(
        today - datetime.timedelta(days=config.history_days),
        today - datetime.timedelta(days=1),
    )


def _create_teams(config, rng, users):
    """Zespoły po kilka osób; każdy ma co tydzień dzień zespołowy (wt.–czw.)."""
    team_count = min(len(TEAM_NAMES), len(users) // TEAM_SIZE)
    members_pool = rng.sample(users, team_count * TEAM_SIZE)
    today = clock.today()
    days = working_days(
        today - datetime.timedelta(days=config.history_days),
        today + datetime.timedelta(days=config.upcoming_days),
    )
    team_days = []
    for index in range(team_count):
        members = members_pool[index * TEAM_SIZE:(index + 1) * TEAM_SIZE]
        lead = members[0]
        lead.role = User.Role.TEAM_LEAD
        lead.save(update_fields=["role"])
        team = Team.objects.create(name=TEAM_NAMES[index], lead=lead)
        team.members.set(members)
        weekday = 1 + index % 3
        team_days += [
            TeamDay(team=team, date=day, note="Planowanie i wspólna praca")
            for day in days
            if day.weekday() == weekday
        ]
    return TeamDay.objects.bulk_create(team_days)


OUTCOME_STATUS = {
    "confirmed": (Status.CONFIRMED, Reason.CHECK_IN),
    "released": (Status.RELEASED, Reason.NO_CHECK_IN),
    "cancelled_late": (Status.CANCELLED_LATE, Reason.CANCELLED_BY_USER),
    "cancelled_on_time": (Status.CANCELLED_ON_TIME, Reason.CANCELLED_BY_USER),
}


def _create_history(config, rng, desks, users, team_days, habits):
    """Minione dni robocze: rezerwacje z kompletną ewidencją zdarzeń (RB-08).
    Kto, gdzie i czy przyjdzie – zależy od ukrytych nawyków (demo_patterns)."""
    arrivals = _morning_arrivals()
    zones = sorted({desk.zone for desk in desks if desk.zone}, key=lambda zone: zone.name)
    expected = {}
    for team_day in team_days:
        expected.setdefault(team_day.date, set()).update(
            team_day.team.members.values_list("pk", flat=True)
        )
    reservations, outcomes = [], []
    for day in _history_days(config):
        demand = DEMAND[day.weekday()] * rng.uniform(0.9, 1.1)
        coming = [
            u for u in users
            if u.pk in expected.get(day, ()) and rng.random() < TEAM_DAY_ATTENDANCE
        ]
        others = [u for u in users if u.pk not in expected.get(day, ())]
        extra = max(0, min(len(others), round(len(users) * demand) - len(coming)))
        wanting = coming + patterns.weighted_sample(
            rng, others, lambda u: habits[u.pk].attendance, extra
        )
        for user, desk in patterns.assign_desks(rng, wanting, desks, habits, zones):
            habit = habits[user.pk]
            booked_days_before = rng.randint(1, 10)
            reservation = Reservation(
                user=user,
                desk=desk,
                date=day,
                arrival_time=patterns.pick_arrival(rng, habit, arrivals),
                created_at=_at(
                    day - datetime.timedelta(days=booked_days_before),
                    datetime.time(rng.randint(8, 20), rng.randint(0, 59)),
                ),
            )
            reservation.confirmation_deadline = reservation.default_confirmation_deadline()
            if user in coming and rng.random() < TEAM_DAY_CHECK_IN:
                reservation.status, reason = Status.CONFIRMED, Reason.CHECK_IN
            else:
                reservation.status, reason = OUTCOME_STATUS[
                    patterns.outcome_kind(rng, habit, day, booked_days_before)
                ]
            reservations.append(reservation)
            outcomes.append(reason)

    Reservation.objects.bulk_create(reservations)
    events = []
    for reservation, reason in zip(reservations, outcomes):
        events.append(_event(reservation, "", Status.ACTIVE, Reason.CREATED, reservation.created_at))
        events.append(
            _event(
                reservation,
                Status.ACTIVE,
                reservation.status,
                reason,
                _final_event_time(rng, reservation),
            )
        )
        if reservation.status == Status.CONFIRMED:
            reservation.checked_in_at = events[-1].occurred_at
    Reservation.objects.bulk_update(
        [r for r in reservations if r.checked_in_at], ["checked_in_at"]
    )
    ReservationEvent.objects.bulk_create(events)
    return reservations


def _final_event_time(rng, reservation):
    arrival = reservation.arrival_at
    if reservation.status == Status.CONFIRMED:
        return arrival + datetime.timedelta(minutes=rng.randint(-20, 40))
    if reservation.status == Status.RELEASED:
        return reservation.confirmation_deadline
    if reservation.status == Status.CANCELLED_LATE:
        return arrival + datetime.timedelta(minutes=rng.randint(5, 50))
    earliest = reservation.created_at + datetime.timedelta(minutes=5)
    return max(earliest, arrival - datetime.timedelta(minutes=rng.randint(30, 900)))


def _event(reservation, from_status, to_status, reason, at):
    return ReservationEvent(
        reservation=reservation,
        from_status=from_status,
        to_status=to_status,
        reason=reason,
        occurred_at=at.replace(microsecond=0),
    )


def _take_over_released_desks(rng, history, users):
    """Ktoś bez rezerwacji rezerwuje zwolnione biurko i potwierdza obecność."""
    busy = {}
    for reservation in history:
        busy.setdefault(reservation.date, set()).add(reservation.user_id)
    step = datetime.timedelta(minutes=settings.ARRIVAL_TIME_STEP_MINUTES)
    latest = arrival_time_choices()[-1]

    taken_over = []
    for released in [r for r in history if r.status == Status.RELEASED]:
        if rng.random() >= TAKEOVER_PROBABILITY:
            continue
        candidates = [u for u in users if u.pk not in busy[released.date]]
        arrival = (released.confirmation_deadline + step).astimezone(
            timezone.get_current_timezone()
        )
        minutes = settings.ARRIVAL_TIME_STEP_MINUTES
        arrival_time = arrival.time().replace(
            minute=arrival.minute // minutes * minutes, second=0, microsecond=0
        )
        if not candidates or arrival_time > latest:
            continue
        user = rng.choice(candidates)
        busy[released.date].add(user.pk)
        reservation = Reservation(
            user=user,
            desk=released.desk,
            date=released.date,
            arrival_time=arrival_time,
            status=Status.CONFIRMED,
            created_at=released.confirmation_deadline + datetime.timedelta(minutes=2),
        )
        reservation.confirmation_deadline = reservation.default_confirmation_deadline()
        reservation.checked_in_at = (
            reservation.created_at + datetime.timedelta(minutes=10)
        ).replace(microsecond=0)
        taken_over.append(reservation)

    Reservation.objects.bulk_create(taken_over)
    ReservationEvent.objects.bulk_create(
        event
        for reservation in taken_over
        for event in (
            _event(reservation, "", Status.ACTIVE, Reason.CREATED, reservation.created_at),
            _event(
                reservation,
                Status.ACTIVE,
                Status.CONFIRMED,
                Reason.CHECK_IN,
                reservation.checked_in_at,
            ),
        )
    )
    return taken_over


def _create_faults(config, rng, desks, users, history):
    """Usterki wynikają ze zużycia (demo_patterns.simulate_wear): stare biurka i te
    często używane psują się częściej. Zwykle zlecane w ciągu dnia roboczego,
    czasem później; ostatnia zostaje otwarta."""
    days = _history_days(config)
    uses_by_day = {}
    for reservation in history:
        if reservation.status == Status.CONFIRMED:
            uses_by_day.setdefault(reservation.date, set()).add(reservation.desk_id)
    fragility = patterns.assign_fragility(rng, desks)
    worn = patterns.simulate_wear(rng, days, desks, uses_by_day, fragility)
    while len(worn) < 2:  # malutkie biuro w krótkim okresie – zawsze coś do pokazania
        worn.append((rng.choice(days), max(desks, key=lambda d: fragility[d.pk])))
    reports = []
    for day, desk in sorted(worn, key=lambda item: (item[0], item[1].pk)):
        reported_at = _at(day, datetime.time(rng.randint(8, 15), rng.randint(0, 59)))
        delay_days = rng.choices([0, 1, 2], weights=[6, 3, 1])[0]
        ordered_day = day
        for _ in range(delay_days):
            ordered_day = next_working_day(ordered_day)
        ordered_at = max(
            reported_at + datetime.timedelta(minutes=30),
            _at(ordered_day, datetime.time(rng.randint(9, 16), 0)),
        )
        reports.append(
            FaultReport(
                desk=desk,
                reported_by=rng.choice(users),
                description=rng.choice(FAULTS),
                status=FaultReport.Status.RESOLVED,
                reported_at=reported_at,
                repair_ordered_at=ordered_at,
                resolved_at=ordered_at + datetime.timedelta(hours=rng.randint(2, 48)),
            )
        )
    latest = reports[-1]
    latest.status = FaultReport.Status.NEW
    latest.repair_ordered_at = latest.resolved_at = None
    return FaultReport.objects.bulk_create(reports)


def _create_upcoming(config, rng, desks, users):
    """Aktywne rezerwacje od jutra; pierwszy pracownik demo ma jedną na pewno."""
    today = clock.today()
    days = working_days(
        today + datetime.timedelta(days=1),
        today + datetime.timedelta(days=config.upcoming_days),
    )
    arrivals = _morning_arrivals()
    created_at = clock.now().replace(microsecond=0)
    reservations = []
    for position, day in enumerate(days):
        # Im dalej w przyszłość, tym mniej osób już zarezerwowało.
        share = DEMAND[day.weekday()] * (0.9 - 0.1 * position)
        wanting = rng.sample(users[1:], min(len(users) - 1, round(len(users) * share)))
        if position == 0:
            wanting = [users[0]] + wanting
        for user, desk in zip(wanting, rng.sample(desks, len(desks))):
            reservation = Reservation(
                user=user,
                desk=desk,
                date=day,
                arrival_time=rng.choice(arrivals),
                created_at=created_at,
            )
            reservation.confirmation_deadline = reservation.default_confirmation_deadline()
            reservations.append(reservation)
    Reservation.objects.bulk_create(reservations)
    ReservationEvent.objects.bulk_create(
        _event(r, "", Status.ACTIVE, Reason.CREATED, created_at) for r in reservations
    )
    return reservations
