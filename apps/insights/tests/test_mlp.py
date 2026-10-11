import numpy as np
import pytest

from apps.insights.mlp import MLP, auc, log_loss


def xor(rng, n):
    X = rng.uniform(-1, 1, (n, 2))
    y = ((X[:, 0] > 0) ^ (X[:, 1] > 0)).astype(float)
    return X, y


def test_hidden_layer_learns_xor_which_a_linear_model_cannot():
    rng = np.random.default_rng(0)
    X, y = xor(rng, 800)
    X_valid, y_valid = xor(rng, 200)
    network = MLP(2, 8, rng)

    network.fit(X, y, X_valid, y_valid, rng, epochs=300, rate=0.03, l2=0)

    accuracy = ((network.predict_proba(X_valid) > 0.5) == y_valid).mean()
    assert accuracy > 0.9


def test_training_lowers_validation_loss():
    rng = np.random.default_rng(1)
    X = rng.normal(size=(500, 3))
    y = (rng.random(500) < 1 / (1 + np.exp(-2 * X[:, 0]))).astype(float)
    network = MLP(3, 4, rng)

    history = network.fit(X[:400], y[:400], X[400:], y[400:], rng)

    assert min(history) < history[0]
    assert log_loss(network.predict_proba(X[400:]), y[400:]) == pytest.approx(min(history))


def test_network_survives_saving_as_json():
    rng = np.random.default_rng(2)
    network = MLP(3, 5, rng)
    X = rng.normal(size=(4, 3))

    copy = MLP.from_dict(network.to_dict())

    assert np.allclose(copy.predict_proba(X), network.predict_proba(X))


def test_auc():
    y = np.array([1, 1, 0, 0])
    assert auc(np.array([0.9, 0.8, 0.2, 0.1]), y) == 1.0
    assert auc(np.array([0.1, 0.2, 0.8, 0.9]), y) == 0.0
    assert auc(np.array([0.5, 0.5]), np.array([1, 1])) is None
