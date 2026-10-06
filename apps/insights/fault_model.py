"""Model ryzyka usterki stanowiska.

Ryzyko to wzór logistyczny p = σ(a · Σ wᵢ·zᵢ + c), gdzie zᵢ to ustandaryzowane
cechy z `fault_features`. Wagi wᵢ dobiera algorytm ewolucyjny tak, żeby lista
„do sprawdzenia” była trafna: spośród k stanowisk o najwyższym ryzyku jak
najwięcej ma dostać zgłoszenie usterki w ciągu kolejnych dni (precision@k).
Ta miara zmienia się skokowo, więc metody gradientowe się do niej nie nadają.
Na koniec a i c dopasowuje regresja logistyczna (skalowanie Platta), żeby
wynik dało się czytać jako prawdopodobieństwo.

Wagi są jawne – zarządca biura widzi, która cecha podniosła ryzyko.
"""

import datetime
from dataclasses import dataclass

import numpy as np
from django.conf import settings
from django.utils.translation import gettext as _

from apps.core import clock
from apps.desks.models import Desk
from apps.reservations.models import Reservation
from apps.reports.kpi import working_days

from .evolution import evolve
from .fault_features import FEATURES, features_on, labels_after, load_history
from .models import TrainedModel, load_model, save_model

# Pierwsze dni historii są tylko kontekstem dla cech (np. liczby użyć od naprawy).
WARM_UP_DAYS = 21
TEST_SHARE = 0.3
MIN_POSITIVES = 5
WEIGHT_PENALTY = 0.001


class NotEnoughData(Exception):
    pass


@dataclass
class Dataset:
    X: np.ndarray
    y: np.ndarray
    groups: np.ndarray  # numer dnia-migawki, z którego pochodzi wiersz


def build_dataset(history, days, horizon_days):
    X, y, groups = [], [], []
    for number, day in enumerate(days):
        X.append(features_on(history, day))
        y.append(labels_after(history, day, horizon_days))
        groups.append(np.full(len(history.desks), number))
    return Dataset(np.vstack(X), np.concatenate(y), np.concatenate(groups))


def top_k(desk_count):
    return max(1, round(desk_count * settings.FAULT_TOP_SHARE))


def precision_at_k(scores, y, groups, k):
    """Średnia po dniach: jaka część k najwyżej ocenionych stanowisk się zepsuła.
    scores ma kształt [wiersz, wariant modelu]; wynik – jeden na wariant."""
    scores = scores.reshape(len(y), -1)
    total = np.zeros(scores.shape[1])
    days = np.unique(groups)
    for day in days:
        rows = groups == day
        day_scores, day_labels = scores[rows], y[rows]
        count = min(k, len(day_labels))
        top = np.argpartition(-day_scores, count - 1, axis=0)[:count]
        total += day_labels[top].mean(axis=0)
    return total / len(days)


def _sigmoid(x):
    return 1.0 / (1.0 + np.exp(-np.clip(x, -30, 30)))


def calibrate(scores, y, iterations=800, rate=0.5):
    """Skalowanie Platta: a, c minimalizujące log-loss dla p = σ(a·s + c)."""
    base = min(max(y.mean(), 1e-3), 1 - 1e-3)
    a, c = 1.0, float(np.log(base / (1 - base)))
    for _ in range(iterations):
        error = _sigmoid(a * scores + c) - y
        a -= rate * float(np.mean(error * scores))
        c -= rate * float(np.mean(error))
    return a, c


def train(today=None, seed=None):
    today = today or clock.today()
    horizon = settings.FAULT_HORIZON_DAYS
    start = today - datetime.timedelta(days=settings.FAULT_HISTORY_DAYS)
    # Okno zaczyna się najwcześniej w dniu pierwszej rezerwacji – puste tygodnie
    # sprzed uruchomienia systemu nauczyłyby model samych zer.
    first = Reservation.objects.order_by("date").values_list("date", flat=True).first()
    if first is not None:
        start = max(start, first)
    desks = list(Desk.objects.order_by("pk"))
    days = working_days(
        start + datetime.timedelta(days=WARM_UP_DAYS), today - datetime.timedelta(days=horizon)
    )
    if not desks or len(days) < 4:
        raise NotEnoughData(_("Za krótka historia, żeby uczyć model."))
    history = load_history(desks, start, today)
    data = build_dataset(history, days, horizon)
    if data.y.sum() < MIN_POSITIVES:
        raise NotEnoughData(_("Za mało zgłoszeń usterek, żeby uczyć model."))

    cut = int(len(days) * (1 - TEST_SHARE))
    learn, check = data.groups < cut, data.groups >= cut
    mean = data.X[learn].mean(axis=0)
    std = data.X[learn].std(axis=0)
    std[std == 0] = 1.0
    Z = (data.X - mean) / std
    k = top_k(len(desks))

    def fitness(population):
        # Średnia z k i 2k: mniej skokowa niż samo k, więc ewolucja mniej się przeucza.
        scores = Z[learn] @ population.T
        quality = sum(
            precision_at_k(scores, data.y[learn], data.groups[learn], size) for size in (k, 2 * k)
        ) / 2
        return quality - WEIGHT_PENALTY * (population ** 2).sum(axis=1)

    rng = np.random.default_rng(settings.INSIGHTS_SEED if seed is None else seed)
    result = evolve(fitness, dims=len(FEATURES), rng=rng)
    weights = result.best / (np.linalg.norm(result.best) or 1.0)
    scale, bias = calibrate(Z[learn] @ weights, data.y[learn])

    tested = precision_at_k(Z[check] @ weights, data.y[check], data.groups[check], k)[0]
    base_rate = float(data.y[check].mean())
    metrics = {
        "precision_at_k": round(float(tested), 4),
        "precision_at_k_train": round(float(precision_at_k(Z[learn] @ weights, data.y[learn], data.groups[learn], k)[0]), 4),
        "base_rate": round(base_rate, 4),
        "lift": round(float(tested) / base_rate, 2) if base_rate else None,
        "k": k,
        "horizon_days": horizon,
        "fault_samples": int(data.y.sum()),
        "generations": len(result.history),
    }
    parameters = {
        "features": FEATURES,
        "weights": [round(float(w), 6) for w in weights],
        "mean": mean.tolist(),
        "std": std.tolist(),
        "scale": scale,
        "bias": bias,
    }
    return save_model(TrainedModel.Kind.FAULT_RISK, parameters, metrics, len(data.y), clock.now())


@dataclass
class DeskRisk:
    desk: object
    probability: float
    values: dict  # surowe wartości cech
    reason: str  # np. "faults_last_90_days:high" – cecha i kierunek, który najbardziej podniósł ryzyko


NO_SIGNAL = "none"


def _reason(z_row, contribution_row):
    """Cecha o największym wkładzie w ryzyko i to, czy jej wartość jest wysoka, czy niska."""
    strongest = int(np.argmax(contribution_row))
    if contribution_row[strongest] <= 0:
        return NO_SIGNAL
    return f"{FEATURES[strongest]}:{'high' if z_row[strongest] > 0 else 'low'}"


def forecast(today=None):
    """Ryzyko usterki sprawnych stanowisk, od największego. None bez wytrenowanego modelu."""
    model = load_model(TrainedModel.Kind.FAULT_RISK)
    if model is None:
        return None
    today = today or clock.today()
    p = model.parameters
    desks = list(
        Desk.objects.filter(status=Desk.Status.OPERATIONAL).select_related("zone").order_by("pk")
    )
    if not desks:
        return []
    history = load_history(desks, today - datetime.timedelta(days=settings.FAULT_HISTORY_DAYS), today)
    X = features_on(history, today)
    Z = (X - np.array(p["mean"])) / np.array(p["std"])
    contributions = Z * np.array(p["weights"])
    probability = _sigmoid(p["scale"] * contributions.sum(axis=1) + p["bias"])
    risks = [
        DeskRisk(
            desk=desk,
            probability=float(probability[row]),
            values=dict(zip(FEATURES, X[row].astype(int).tolist())),
            reason=_reason(Z[row], contributions[row]),
        )
        for row, desk in enumerate(desks)
    ]
    return sorted(risks, key=lambda risk: -risk.probability)
