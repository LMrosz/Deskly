import datetime

import pytest
from django.utils import timezone

from apps.insights.models import TrainedModel, load_model, save_model

AT = timezone.make_aware(datetime.datetime(2026, 12, 2, 3, 0))


@pytest.mark.django_db
def test_saving_again_replaces_previous_version():
    save_model(TrainedModel.Kind.FAULT_RISK, {"w": [1, 2]}, {"precision": 0.5}, 100, AT)
    save_model(TrainedModel.Kind.FAULT_RISK, {"w": [3, 4]}, {"precision": 0.7}, 120, AT)

    model = load_model(TrainedModel.Kind.FAULT_RISK)
    assert TrainedModel.objects.count() == 1
    assert model.parameters == {"w": [3, 4]} and model.samples == 120


@pytest.mark.django_db
def test_missing_model_is_none():
    assert load_model(TrainedModel.Kind.NO_SHOW) is None
