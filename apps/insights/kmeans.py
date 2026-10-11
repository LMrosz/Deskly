"""Grupowanie k-średnich (k-means++) w numpy."""

from dataclasses import dataclass

import numpy as np


@dataclass
class Clustering:
    labels: np.ndarray
    centroids: np.ndarray
    inertia: float  # suma kwadratów odległości od środków grup


def _initial_centroids(X, k, rng):
    """k-means++: kolejne środki losowane z prawdopodobieństwem ~ odległość²."""
    centroids = [X[rng.integers(len(X))]]
    for _ in range(1, k):
        distance = np.min(((X[:, None, :] - np.array(centroids)[None]) ** 2).sum(axis=2), axis=1)
        if distance.sum() == 0:
            centroids.append(X[rng.integers(len(X))])
        else:
            centroids.append(X[rng.choice(len(X), p=distance / distance.sum())])
    return np.array(centroids)


def _run(X, k, rng, iterations):
    centroids = _initial_centroids(X, k, rng)
    for _ in range(iterations):
        distances = ((X[:, None, :] - centroids[None]) ** 2).sum(axis=2)
        labels = distances.argmin(axis=1)
        moved = np.array(
            [X[labels == c].mean(axis=0) if np.any(labels == c) else centroids[c] for c in range(k)]
        )
        if np.allclose(moved, centroids):
            break
        centroids = moved
    distances = ((X[:, None, :] - centroids[None]) ** 2).sum(axis=2)
    labels = distances.argmin(axis=1)
    return Clustering(labels, centroids, float(distances.min(axis=1).sum()))


def kmeans(X, k, rng, iterations=100, restarts=8):
    """Najlepszy (najmniejsza inercja) z kilku startów."""
    k = max(1, min(k, len(X)))
    return min((_run(X, k, rng, iterations) for _ in range(restarts)), key=lambda c: c.inertia)
