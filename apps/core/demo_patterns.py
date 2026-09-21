"""Ukryte wzorce w danych demo, których modele AI mają się nauczyć.

Prawdziwe biuro nie jest losowe: jedni zawsze przychodzą, inni rezerwują „na
wszelki wypadek”, a stare krzesła psują się częściej niż nowe. Gdyby dane demo
były jednorodnym szumem, modele nie miałyby czego znaleźć. Parametry są tu,
a nie w bazie – aplikacja ich nie zna i musi je odkryć z historii.
"""

import datetime
import math
from dataclasses import dataclass

# (nazwa, udział, szansa nieprzyjścia bez odwołania, szansa późnego odwołania, chęć przychodzenia)
PERSONAS = [
    ("reliable", 0.60, 0.03, 0.02, 1.0),
    ("occasional", 0.25, 0.12, 0.05, 0.55),
    ("unreliable", 0.15, 0.35, 0.08, 0.9),
]

# Poniedziałek i piątek: więcej rezerwacji „na zapas”, które przepadają.
NO_SHOW_BY_WEEKDAY = {0: 1.3, 1: 1.0, 2: 1.0, 3: 1.0, 4: 1.6}
# Każdy dzień wyprzedzenia ponad dwa zwiększa ryzyko o tyle (rezerwacja daleko w przód).
NO_SHOW_PER_LEAD_DAY = 0.08
ON_TIME_CANCEL = 0.07
# Ile osób trzyma się swojej strefy, jeśli jest w niej wolne biurko.
ZONE_LOYALTY = 0.7


@dataclass(frozen=True)
class Habit:
    persona: str
    no_show: float
    late_cancel: float
    attendance: float
    early_bird: bool
    zone_index: int


def assign_habits(rng, users, zone_count):
    habits = {}
    for user in users:
        roll = rng.random()
        for name, share, no_show, late_cancel, attendance in PERSONAS:
            if roll < share:
                break
            roll -= share
        habits[user.pk] = Habit(
            persona=name,
            no_show=no_show * rng.uniform(0.7, 1.3),
            late_cancel=late_cancel,
            attendance=attendance,
            early_bird=rng.random() < 0.4,
            zone_index=rng.randrange(zone_count) if zone_count else 0,
        )
    return habits


def no_show_probability(habit, day, booked_days_before):
    lead = 1 + NO_SHOW_PER_LEAD_DAY * max(0, booked_days_before - 2)
    return min(0.85, habit.no_show * NO_SHOW_BY_WEEKDAY[day.weekday()] * lead)


def outcome_kind(rng, habit, day, booked_days_before):
    """Jedno z: "confirmed", "released", "cancelled_late", "cancelled_on_time"."""
    roll = rng.random()
    for kind, probability in (
        ("released", no_show_probability(habit, day, booked_days_before)),
        ("cancelled_late", habit.late_cancel),
        ("cancelled_on_time", ON_TIME_CANCEL),
    ):
        if roll < probability:
            return kind
        roll -= probability
    return "confirmed"


def pick_arrival(rng, habit, arrivals):
    split = [t for t in arrivals if (t <= datetime.time(8, 30)) == habit.early_bird]
    return rng.choice(split or arrivals)


def weighted_sample(rng, items, weights, k):
    """Losowanie bez zwracania z wagami (Efraimidis–Spirakis)."""
    keyed = sorted(items, key=lambda item: -math.log(rng.random()) / weights(item))
    return keyed[:k]


def assign_desks(rng, users, desks, habits, zones):
    """Biurko dla każdej osoby, najchętniej w jej strefie; gdy biurek brak – mniej osób."""
    free_by_zone = {}
    for desk in rng.sample(desks, len(desks)):
        free_by_zone.setdefault(desk.zone_id, []).append(desk)
    pairs = []
    for user in users:
        favourite = zones[habits[user.pk].zone_index].pk if zones else None
        pool = free_by_zone.get(favourite)
        if not (pool and rng.random() < ZONE_LOYALTY):
            pool = next((p for p in free_by_zone.values() if p), None)
        if pool is None:
            break
        pairs.append((user, pool.pop()))
    return pairs


# Zużycie biurek: część sprzętu jest stara i psuje się kilka razy częściej,
# a każde użycie od ostatniej naprawy podnosi ryzyko awarii.
WORN_SHARE = 0.15
WORN_FRAGILITY = 4.0
FAULT_BASE_HAZARD = 0.005  # szansa usterki sprawnego, nowego biurka w dzień roboczy
USES_DOUBLING_HAZARD = 20  # po tylu użyciach od naprawy ryzyko jest dwa razy większe


def assign_fragility(rng, desks):
    return {
        desk.pk: WORN_FRAGILITY if rng.random() < WORN_SHARE else rng.uniform(0.5, 1.0)
        for desk in desks
    }


def fault_hazard(fragility, uses_since_repair):
    return min(0.5, FAULT_BASE_HAZARD * fragility * (1 + uses_since_repair / USES_DOUBLING_HAZARD))


def simulate_wear(rng, days, desks, uses_by_day, fragility):
    """Zwraca listę (dzień, biurko) awarii. uses_by_day: dzień -> zbiór id biurek
    użytych (potwierdzona obecność) tego dnia. Naprawa zeruje licznik użyć."""
    uses = {desk.pk: 0 for desk in desks}
    faults = []
    for day in days:
        used = uses_by_day.get(day, set())
        for desk in desks:
            if rng.random() < fault_hazard(fragility[desk.pk], uses[desk.pk]):
                faults.append((day, desk))
                uses[desk.pk] = 0
            elif desk.pk in used:
                uses[desk.pk] += 1
    return faults
