"""Mała sieć neuronowa (perceptron wielowarstwowy) w numpy.

Wejście → warstwa ukryta (tanh) → jedno wyjście (sigmoida) = prawdopodobieństwo.
Uczenie: entropia krzyżowa, optymalizator Adam, mini-paczki, kara L2 na wagi
i wczesne zatrzymanie, gdy błąd na danych walidacyjnych przestaje spadać.
Kilkaset parametrów – trening trwa sekundy na CPU.
"""

import numpy as np


def _sigmoid(x):
    return 1.0 / (1.0 + np.exp(-np.clip(x, -30, 30)))


def log_loss(p, y):
    p = np.clip(p, 1e-7, 1 - 1e-7)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


class MLP:
    def __init__(self, inputs, hidden, rng):
        self.W1 = rng.normal(0, 1 / np.sqrt(inputs), (inputs, hidden))
        self.b1 = np.zeros(hidden)
        self.W2 = rng.normal(0, 1 / np.sqrt(hidden), (hidden, 1))
        self.b2 = np.zeros(1)

    @property
    def parameters(self):
        return [self.W1, self.b1, self.W2, self.b2]

    def _forward(self, X):
        hidden = np.tanh(X @ self.W1 + self.b1)
        return hidden, _sigmoid(hidden @ self.W2 + self.b2).ravel()

    def predict_proba(self, X):
        return self._forward(X)[1]

    def _gradients(self, X, y, l2):
        hidden, p = self._forward(X)
        error = (p - y)[:, None] / len(y)  # pochodna entropii krzyżowej po wejściu sigmoidy
        dW2 = hidden.T @ error + l2 * self.W2
        dhidden = error @ self.W2.T * (1 - hidden ** 2)
        dW1 = X.T @ dhidden + l2 * self.W1
        return [dW1, dhidden.sum(axis=0), dW2, error.sum(axis=0)]

    def fit(self, X, y, X_valid, y_valid, rng, epochs=200, batch=64, rate=0.01, l2=1e-3, patience=15):
        """Zwraca historię błędu walidacyjnego; zostawia wagi z najlepszej epoki."""
        moments = [np.zeros_like(p) for p in self.parameters]
        squares = [np.zeros_like(p) for p in self.parameters]
        beta1, beta2, step = 0.9, 0.999, 0
        best, best_loss, waited, history = None, np.inf, 0, []
        for _ in range(epochs):
            order = rng.permutation(len(y))
            for start in range(0, len(y), batch):
                rows = order[start:start + batch]
                step += 1
                for i, grad in enumerate(self._gradients(X[rows], y[rows], l2)):
                    moments[i] = beta1 * moments[i] + (1 - beta1) * grad
                    squares[i] = beta2 * squares[i] + (1 - beta2) * grad ** 2
                    corrected = moments[i] / (1 - beta1 ** step)
                    scale = np.sqrt(squares[i] / (1 - beta2 ** step)) + 1e-8
                    self.parameters[i] -= rate * corrected / scale
            loss = log_loss(self.predict_proba(X_valid), y_valid)
            history.append(loss)
            if loss < best_loss - 1e-5:
                best, best_loss, waited = [p.copy() for p in self.parameters], loss, 0
            else:
                waited += 1
                if waited >= patience:
                    break
        if best is not None:
            self.W1, self.b1, self.W2, self.b2 = best
        return history

    def to_dict(self):
        return {name: getattr(self, name).tolist() for name in ("W1", "b1", "W2", "b2")}

    @classmethod
    def from_dict(cls, data):
        network = cls.__new__(cls)
        for name in ("W1", "b1", "W2", "b2"):
            setattr(network, name, np.array(data[name]))
        return network


def auc(scores, y):
    """Pole pod krzywą ROC: szansa, że losowa rezerwacja „przepadła” ma wyższy
    wynik niż losowa wykorzystana (0,5 = zgadywanie)."""
    positives, negatives = scores[y == 1], scores[y == 0]
    if not len(positives) or not len(negatives):
        return None
    ranks = np.argsort(np.argsort(np.concatenate([positives, negatives]))) + 1
    return float((ranks[: len(positives)].sum() - len(positives) * (len(positives) + 1) / 2) / (len(positives) * len(negatives)))
