import datetime

import numpy as np
import pytest
from django.utils import timezone

from apps.insights.fault_features import (
    FAULT_MEMORY_DAYS,
    DeskHistory,
    features_on,
    labels_after,
    load_history,
)
from apps.maintenance.models import FaultReport
from apps.reservations.tests.factories import make_desk, make_reservation, make_user

START = datetime.date(2026, 11, 1)


def history(uses, faults):
    return DeskHistory([object()] * len(uses), START, np.array(uses, float), np.array(faults, float))


def day(n):
    return START + datetime.timedelta(days=n)


def test_uses_since_repair_restart_after_fault():
    h = history([[1, 1, 0, 1, 1, 1]], [[0, 0, 1, 0, 0, 0]])

    uses_since, recent, faults, days_since = features_on(h, day(5))[0]

    assert uses_since == 3 and recent == 5 and faults == 1 and days_since == 3


def test_desk_without_faults_counts_all_uses():
    h = history([[1, 0, 1]], [[0, 0, 0]])

    assert list(features_on(h, day(2))[0]) == [2, 2, 0, FAULT_MEMORY_DAYS]


def test_features_ignore_the_future_and_labels_look_ahead():
    h = history([[1, 1, 1, 1]], [[0, 0, 0, 1]])

    assert features_on(h, day(1))[0][2] == 0
    assert labels_after(h, day(1), horizon_days=1)[0] == 0
    assert labels_after(h, day(1), horizon_days=2)[0] == 1


@pytest.mark.django_db
def test_history_is_loaded_from_reservations_and_reports():
    user, desk, other = make_user(), make_desk("A-1"), make_desk("A-2")
    make_reservation(user=user, desk=desk, date=day(1), status="confirmed")
    make_reservation(user=user, desk=other, date=day(2), status="released")
    FaultReport.objects.create(
        desk=desk, reported_by=user, description="x",
        reported_at=timezone.make_aware(datetime.datetime(2026, 11, 3, 10, 0)),
    )

    h = load_history([desk, other], START, day(4))

    assert h.uses.tolist() == [[0, 1, 0, 0, 0], [0, 0, 0, 0, 0]]
    assert h.faults[0].tolist() == [0, 0, 1, 0, 0]
    assert h.end == day(4)
