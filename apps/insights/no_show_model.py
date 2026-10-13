"""Sieć neuronowa przewidująca, że rezerwacja przepadnie: stanowisko zostanie
zwolnione bez obecności albo odwołane po terminie.

Każda rezerwacja to jeden przykład. Cechy osoby liczone są wyłącznie z jej
rezerwacji *sprzed* danego dnia, więc model nie podgląda przyszłości. Dni są
dzielone w czasie: 60% najstarszych do nauki, 20% do wczesnego zatrzymania,
20% najnowszych do oceny. Wynik porównujemy z prostą regułą „dotychczasowy
odsetek przepadłych rezerwacji tej osoby” – sieć ma sens tylko, jeśli ją bije.
"""

import datetime
from collections import defaultdict

import numpy as np
from django.conf import settings
from django.utils.translation import gettext as _

from apps.core import clock
from apps.reservations.models import Reservation

from .exceptions import NotEnoughData
from .mlp import MLP, auc
from .models import TrainedModel, load_model, save_model
from .profiling_features import FINISHED, profiled_users, team_days_by_user

INPUTS = [
    "prior_wasted_rate",
    "prior_late_cancel_rate",
    "prior_bookings",
    "lead_days",
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "arrival_hour",
    "team_day",
]
HIDDEN = 8
WASTED = (Reservation.Status.RELEASED, Reservation.Status.CANCELLED_LATE)
# Wygładzanie odsetków: osoba bez historii dostaje średnią biura.
PRIOR_WEIGHT = 5
MIN_EXAMPLES = 200
MIN_WASTED = 20


class History:
    """Dotychczasowe rezerwacje każdej osoby, dopisywane dzień po dniu."""

    def __init__(self, base_rate):
        self.base_rate = base_rate
        self.count = defaultdict(int)
        self.wasted = defaultdict(int)
        self.late = defaultdict(int)

    def add(self, user_id, status):
        self.count[user_id] += 1
        self.wasted[user_id] += status in WASTED
        self.late[user_id] += status == Reservation.Status.CANCELLED_LATE

    def rates(self, user_id):
        n = self.count[user_id]
        return (
            (self.wasted[user_id] + PRIOR_WEIGHT * self.base_rate) / (n + PRIOR_WEIGHT),
            (self.late[user_id] + PRIOR_WEIGHT * self.base_rate / 4) / (n + PRIOR_WEIGHT),
            np.log1p(n),
        )


def encode(history, user_id, day, lead_days, arrival, team_day):
    weekday = [0.0] * 5
    if day.weekday() < 5:
        weekday[day.weekday()] = 1.0
    return [
        *history.rates(user_id),
        min(max(lead_days, 0), 30),
        *weekday,
        arrival.hour + arrival.minute / 60,
        float(team_day),
    ]


def _lead(row):
    return (row["date"] - clock.localtime(row["created_at"]).date()).days


def build_examples(users, start, end):
    rows = list(
        Reservation.objects.filter(
            user__in=users, date__range=(start, end), status__in=FINISHED, date__week_day__in=[2, 3, 4, 5, 6]
        )
        .order_by("date")
        .values("user_id", "date", "status", "created_at", "arrival_time")
    )
    if not rows:
        raise NotEnoughData(_("Brak zakończonych rezerwacji do nauki."))
    base_rate = sum(r["status"] in WASTED for r in rows) / len(rows)
    team_days = team_days_by_user(users, start, end)
    history = History(base_rate)
    X, y, days = [], [], []
    for day_rows in _by_day(rows):
        for row in day_rows:  # cechy z historii sprzed dnia, dopiero potem dopisujemy ten dzień
            X.append(encode(history, row["user_id"], row["date"], _lead(row), row["arrival_time"],
                            row["date"] in team_days[row["user_id"]]))
            y.append(float(row["status"] in WASTED))
            days.append(row["date"])
        for row in day_rows:
            history.add(row["user_id"], row["status"])
    return np.array(X), np.array(y), np.array(days), history


def _by_day(rows):
    current, bucket = None, []
    for row in rows:
        if row["date"] != current and bucket:
            yield bucket
            bucket = []
        current = row["date"]
        bucket.append(row)
    if bucket:
        yield bucket


def window(today):
    end = today - datetime.timedelta(days=1)
    return end - datetime.timedelta(days=settings.PROFILING_HISTORY_DAYS - 1), end


def train(today=None, seed=None):
    if not settings.PROFILING_ENABLED:
        TrainedModel.objects.filter(kind=TrainedModel.Kind.NO_SHOW).delete()
        raise NotEnoughData(_("Profilowanie jest wyłączone w tej instalacji."))
    today = today or clock.today()
    start, end = window(today)
    X, y, days, _history = build_examples(profiled_users(), start, end)
    if len(y) < MIN_EXAMPLES or y.sum() < MIN_WASTED:
        raise NotEnoughData(_("Za mało rezerwacji, żeby uczyć sieć."))
    unique_days = np.unique(days)
    learn_until = unique_days[int(len(unique_days) * 0.6)]
    check_from = unique_days[int(len(unique_days) * 0.8)]
    learn, valid, check = days < learn_until, (days >= learn_until) & (days < check_from), days >= check_from

    mean, std = X[learn].mean(axis=0), X[learn].std(axis=0)
    std[std == 0] = 1.0
    Z = (X - mean) / std
    rng = np.random.default_rng(settings.INSIGHTS_SEED if seed is None else seed)
    network = MLP(len(INPUTS), HIDDEN, rng)
    network.fit(Z[learn], y[learn], Z[valid], y[valid], rng)

    metrics = {
        "auc": _round(auc(network.predict_proba(Z[check]), y[check])),
        "auc_baseline": _round(auc(X[check][:, 0], y[check])),
        "wasted_rate": round(float(y[check].mean()), 4),
        "test_reservations": int(check.sum()),
        "hidden": HIDDEN,
    }
    parameters = {"inputs": INPUTS, "network": network.to_dict(), "mean": mean.tolist(), "std": std.tolist(),
                  "base_rate": float(y.mean())}
    return save_model(TrainedModel.Kind.NO_SHOW, parameters, metrics, len(y), clock.now())


def _round(value):
    return None if value is None else round(value, 4)


class Predictor:
    """Prognozy z zapisanego modelu; historia osób liczona z całego okna profilowania."""

    def __init__(self, model, today=None):
        self.today = today or clock.today()
        p = model.parameters
        self.network = MLP.from_dict(p["network"])
        self.mean, self.std = np.array(p["mean"]), np.array(p["std"])
        self.base_rate = p["base_rate"]
        start, end = window(self.today)
        self.users = profiled_users()
        try:
            _X, _y, _days, self.history = build_examples(self.users, start, end)
        except NotEnoughData:
            self.history = History(self.base_rate)
        self.team_days = team_days_by_user(self.users, self.today, self.today + datetime.timedelta(days=60))

    def probabilities(self, rows):
        if not rows:
            return np.array([])
        X = np.array([encode(self.history, user_id, day, lead, arrival, day in self.team_days[user_id])
                      for user_id, day, lead, arrival in rows])
        return self.network.predict_proba((X - self.mean) / self.std)


def predictor(today=None):
    model = load_model(TrainedModel.Kind.NO_SHOW)
    return Predictor(model, today) if model else None


def expected_wasted(days, today=None):
    """Dla każdego dnia: (dzień, aktywne rezerwacje, spodziewana liczba przepadłych).
    Osoby bez profilowania (sprzeciw) liczymy średnią biura – bez prognozy indywidualnej."""
    current = predictor(today)
    if current is None:
        return None
    profiled = set(current.users.values_list("pk", flat=True))
    rows = Reservation.objects.filter(date__in=days, status=Reservation.Status.ACTIVE).values_list(
        "user_id", "date", "created_at", "arrival_time"
    )
    known, counts, unknown = [], defaultdict(int), defaultdict(int)
    for user_id, day, created_at, arrival in rows:
        counts[day] += 1
        if user_id in profiled:
            known.append((user_id, day, (day - clock.localtime(created_at).date()).days, arrival))
        else:
            unknown[day] += 1
    expected = defaultdict(float)
    for (_user, day, _lead, _arrival), probability in zip(known, current.probabilities(known)):
        expected[day] += probability
    return [(day, counts[day], expected[day] + unknown[day] * current.base_rate) for day in days]
