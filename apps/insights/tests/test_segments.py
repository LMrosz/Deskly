import numpy as np

from apps.insights.kmeans import kmeans
from apps.insights.profiling_features import PROFILE_FEATURES
from apps.insights.segments import BALANCED, name_segments


def test_kmeans_separates_clear_groups():
    rng = np.random.default_rng(0)
    centres = np.array([[0, 0], [6, 6], [0, 6]])
    X = np.vstack([rng.normal(c, 0.5, (30, 2)) for c in centres])

    result = kmeans(X, 3, np.random.default_rng(1))

    groups = [set(result.labels[i * 30:(i + 1) * 30]) for i in range(3)]
    assert all(len(group) == 1 for group in groups)
    assert len(set.union(*groups)) == 3


def test_kmeans_with_fewer_points_than_groups():
    result = kmeans(np.array([[1.0, 2.0]]), 4, np.random.default_rng(0))

    assert result.labels.tolist() == [0]


def centroid(**values):
    row = np.zeros(len(PROFILE_FEATURES))
    for name, value in values.items():
        row[PROFILE_FEATURES.index(name)] = value
    return row


def test_groups_are_named_after_what_makes_them_stand_out():
    centroids = [
        centroid(bookings_per_week=1.2),
        centroid(no_show_rate=1.5, bookings_per_week=1.5),
        centroid(bookings_per_week=-1.0),
        centroid(arrival_hour=0.1),
    ]

    assert name_segments(centroids) == ["regular", "books_ahead", "occasional", BALANCED]
