import datetime

import numpy as np
import pytest
from django.utils import timezone

from apps.core.demo import DemoConfig, seed_demo
from apps.insights.no_show_model import History, NotEnoughData, build_examples, predictor, train
from apps.reservations.tests.factories import make_desk, make_reservation, make_user


def test_history_smooths_rates_towards_office_average():
    history = History(base_rate=0.2)

    assert history.rates(1)[0] == pytest.approx(0.2)
    for _ in range(5):
        history.add(1, "released")
    assert history.rates(1)[0] == pytest.approx(0.6)


@pytest.mark.django_db
def test_examples_only_use_earlier_days():
    user = make_user()
    first, second = datetime.date(2026, 11, 2), datetime.date(2026, 11, 3)
    created = timezone.make_aware(datetime.datetime(2026, 10, 30, 12))
    make_reservation(user=user, desk=make_desk("A-1"), date=first, status="released", created_at=created)
    make_reservation(user=user, desk=make_desk("A-2"), date=second, status="confirmed", created_at=created)

    X, y, days, _history = build_examples([user], first, second)

    assert y.tolist() == [1.0, 0.0]
    assert X[0][2] == 0  # brak wcześniejszych rezerwacji
    assert X[1][0] > X[0][0]  # po przepadłej rezerwacji ryzyko rośnie
    assert X[0][4] == 1.0 and X[1][5] == 1.0  # poniedziałek, wtorek


@pytest.mark.django_db
def test_too_little_history(set_now):
    set_now(2026, 12, 2, 3, 0)

    with pytest.raises(NotEnoughData):
        train()
    assert predictor() is None


@pytest.fixture
def office(db, set_now, settings):
    settings.PROFILING_HISTORY_DAYS = 120
    set_now(2026, 12, 2, 3, 0)
    seed_demo(DemoConfig(desks=60, users=80, zones=2, history_days=120, upcoming_days=3))


def test_network_beats_chance_on_unseen_days(office):
    model = train()

    assert model.metrics["auc"] > 0.6
    assert model.metrics["auc"] >= model.metrics["auc_baseline"] - 0.03
    assert len(model.parameters["network"]["W1"]) == 11


def test_predictor_scores_upcoming_reservations(office):
    train()
    from apps.reservations.models import Reservation

    upcoming = Reservation.objects.filter(status="active")[:20]
    rows = [(r.user_id, r.date, 1, r.arrival_time) for r in upcoming]

    probabilities = predictor().probabilities(rows)

    assert len(probabilities) == len(rows)
    assert np.all((probabilities > 0) & (probabilities < 1))
