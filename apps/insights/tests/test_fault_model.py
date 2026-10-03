import numpy as np
import pytest

from apps.core.demo import DemoConfig, seed_demo
from apps.insights import fault_model
from apps.insights.fault_model import NotEnoughData, calibrate, forecast, precision_at_k, train
from apps.insights.models import TrainedModel


def test_precision_at_k_scores_each_day_separately():
    y = np.array([1, 0, 0, 0, 1, 0])
    groups = np.array([0, 0, 0, 1, 1, 1])
    good = np.array([0.9, 0.1, 0.2, 0.1, 0.8, 0.3])
    bad = -good

    result = precision_at_k(np.column_stack([good, bad]), y, groups, k=1)

    assert result.tolist() == [1.0, 0.0]


def test_calibration_matches_observed_frequency():
    rng = np.random.default_rng(0)
    scores = rng.normal(size=4000)
    y = (rng.random(4000) < 1 / (1 + np.exp(-(2 * scores - 1)))).astype(float)

    a, c = calibrate(scores, y)

    assert a == pytest.approx(2, abs=0.3) and c == pytest.approx(-1, abs=0.3)


@pytest.mark.django_db
def test_without_history_there_is_nothing_to_learn(set_now):
    set_now(2026, 12, 2, 3, 0)

    with pytest.raises(NotEnoughData):
        train()
    assert forecast() is None


@pytest.fixture
def office(db, set_now, settings):
    settings.FAULT_HISTORY_DAYS = 150
    set_now(2026, 12, 2, 3, 0)
    seed_demo(DemoConfig(desks=80, users=100, zones=2, history_days=150, upcoming_days=0))


def test_model_beats_random_choice_on_unseen_days(office):
    model = train()

    assert model.kind == TrainedModel.Kind.FAULT_RISK
    # Usterki są rzadkie i losowe – nawet model znający ukryte zużycie osiąga
    # tu lift ok. 2, więc wymagamy wyraźnie lepszego wyniku niż losowanie.
    assert model.metrics["lift"] > 1.3
    assert len(model.parameters["weights"]) == 4


def test_forecast_ranks_operational_desks_with_reasons(office):
    train()

    risks = forecast()

    probabilities = [risk.probability for risk in risks]
    assert probabilities == sorted(probabilities, reverse=True)
    assert all(0 < p < 1 for p in probabilities)
    assert all(risk.desk.is_operational for risk in risks)
    assert risks[0].reason.split(":")[0] in fault_model.FEATURES


def test_reason_names_feature_and_direction():
    from apps.insights.fault_model import _reason
    from apps.insights.labels import FEATURE_REASONS

    # niska wartość cechy z ujemną wagą podnosi ryzyko
    assert _reason(np.array([0.5, -2.0, 0, 0]), np.array([0.1, 0.8, 0, 0])) == "uses_last_14_days:low"
    assert _reason(np.array([1, 1, 1, 1]), np.array([-0.1, -0.2, 0, -0.3])) == "none"
    assert all(f"{name}:{side}" in FEATURE_REASONS for name in fault_model.FEATURES for side in ("high", "low"))



@pytest.mark.django_db
def test_window_longer_than_history_starts_at_first_reservation(set_now, settings):
    settings.FAULT_HISTORY_DAYS = 400
    set_now(2026, 12, 2, 3, 0)
    seed_demo(DemoConfig(desks=80, users=100, zones=2, history_days=150, upcoming_days=0))

    model = train()

    assert model.parameters["mean"][0] > 1  # średnia liczba użyć od naprawy z prawdziwych dni
    assert model.metrics["lift"] > 1.3
