"""Trening wszystkich modeli naraz – z zadania nocnego i z komendy."""

import logging

from . import fault_model, no_show_model, profiling
from .exceptions import NotEnoughData

logger = logging.getLogger(__name__)

TRAINERS = {
    "fault_risk": fault_model.train,
    "no_show": no_show_model.train,
    # Po sieci – profile korzystają z jej prognoz.
    "profiles": profiling.build_profiles,
}


def train_all():
    """Zwraca {model: wynik}. Brak danych dla jednego modelu nie blokuje pozostałych."""
    results = {}
    for name, trainer in TRAINERS.items():
        try:
            model = trainer()
        except NotEnoughData as error:
            logger.info("Model %s nie został wytrenowany: %s", name, error)
            results[name] = str(error)
        else:
            results[name] = model.metrics
    return results
