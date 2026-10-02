from io import StringIO

import pytest
from django.conf import settings
from django.core.management import call_command

from apps.insights.tasks import train_insight_models


@pytest.mark.django_db
def test_task_reports_missing_data_instead_of_failing(set_now):
    set_now(2026, 12, 2, 3, 0)

    result = train_insight_models()

    assert "Za krótka historia" in result["fault_risk"]


@pytest.mark.django_db
def test_command_prints_result_for_each_model(set_now):
    set_now(2026, 12, 2, 3, 0)
    out = StringIO()

    call_command("train_insights", stdout=out)

    assert out.getvalue().startswith("fault_risk:")


def test_training_runs_every_night():
    entry = settings.CELERY_BEAT_SCHEDULE["train-insight-models"]

    assert entry["task"] == "apps.insights.tasks.train_insight_models"
    assert entry["schedule"].hour == {3}
