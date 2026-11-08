"""Cechy stanowiska na koniec danego dnia – wejście modelu przewidywania usterek.

Historia jest ładowana raz do macierzy [stanowisko × dzień], a cechy dla
dowolnego dnia liczy się wektorowo. Cechy dnia t korzystają wyłącznie z dni
<= t, etykieta – z dni po t, więc model nie „podgląda” przyszłości.
"""

import datetime
from dataclasses import dataclass

import numpy as np

from apps.core import clock
from apps.maintenance.models import FaultReport
from apps.reservations.models import Reservation

FEATURES = [
    "uses_since_repair",
    "uses_last_14_days",
    "faults_last_90_days",
    "days_since_fault",
]
RECENT_USE_DAYS = 14
FAULT_MEMORY_DAYS = 90


@dataclass
class DeskHistory:
    desks: list
    start: datetime.date
    uses: np.ndarray  # [stanowisko, dzień] 1 = potwierdzona obecność
    faults: np.ndarray  # [stanowisko, dzień] liczba zgłoszeń usterek

    @property
    def end(self):
        return self.start + datetime.timedelta(days=self.uses.shape[1] - 1)

    def index(self, day):
        return (day - self.start).days


def load_history(desks, start, end):
    position = {desk.pk: row for row, desk in enumerate(desks)}
    days = (end - start).days + 1
    uses = np.zeros((len(desks), days))
    faults = np.zeros((len(desks), days))
    confirmed = Reservation.objects.filter(
        status__in=Reservation.USED_STATUSES, date__range=(start, end), desk_id__in=position
    ).values_list("desk_id", "date")
    for desk_id, day in confirmed:
        uses[position[desk_id], (day - start).days] = 1
    reported = FaultReport.objects.filter(desk_id__in=position).values_list("desk_id", "reported_at")
    for desk_id, moment in reported:
        day = clock.localtime(moment).date()
        if start <= day <= end:
            faults[position[desk_id], (day - start).days] += 1
    return DeskHistory(list(desks), start, uses, faults)


def features_on(history, day):
    """Macierz [stanowisko, cecha] na koniec dnia `day`."""
    t = history.index(day)
    uses = history.uses[:, : t + 1]
    faults = history.faults[:, : t + 1]

    had_fault = faults.any(axis=1)
    last_fault = t - np.argmax(faults[:, ::-1] > 0, axis=1)
    days_since = np.where(had_fault, t - last_fault, FAULT_MEMORY_DAYS)
    used_until = np.cumsum(uses, axis=1)
    uses_before_fault = np.where(had_fault, used_until[np.arange(len(uses)), last_fault], 0)

    return np.column_stack(
        [
            used_until[:, -1] - uses_before_fault,
            uses[:, max(0, t - RECENT_USE_DAYS + 1):].sum(axis=1),
            faults[:, max(0, t - FAULT_MEMORY_DAYS + 1):].sum(axis=1),
            np.minimum(days_since, FAULT_MEMORY_DAYS),
        ]
    ).astype(float)


def labels_after(history, day, horizon_days):
    """1, jeśli stanowisko dostało zgłoszenie usterki w ciągu `horizon_days` po `day`."""
    t = history.index(day)
    return (history.faults[:, t + 1 : t + 1 + horizon_days].sum(axis=1) > 0).astype(float)
