import pytest
from django.urls import reverse

from apps.core.demo import DemoConfig, seed_demo
from apps.insights.models import TrainedModel


def test_employee_cannot_see_forecast(employee_client):
    assert employee_client.get(reverse("insights:faults")).status_code == 403


def test_page_explains_missing_model(manager_client):
    response = manager_client.get(reverse("insights:faults"))

    assert response.status_code == 200
    assert response.context["page"] is None
    assert reverse("insights:faults_retrain") in response.content.decode()


def test_retrain_without_history_shows_reason(manager_client, set_now):
    set_now(2026, 12, 2, 12, 0)

    response = manager_client.post(reverse("insights:faults_retrain"), follow=True)

    assert "Za krótka historia" in response.content.decode()
    assert not TrainedModel.objects.exists()


@pytest.mark.django_db
def test_trained_model_lists_desks_to_check(manager_client, set_now, settings):
    settings.FAULT_HISTORY_DAYS = 150
    set_now(2026, 12, 2, 12, 0)
    seed_demo(DemoConfig(desks=80, users=100, zones=2, history_days=150, upcoming_days=0))

    manager_client.post(reverse("insights:faults_retrain"))
    response = manager_client.get(reverse("insights:faults"))

    rows = list(response.context["page"])
    k = response.context["metrics"]["k"]
    assert [row["to_check"] for row in rows[: k + 1]] == [True] * k + [False]
    content = response.content.decode()
    assert "do sprawdzenia" in content and "trafniej niż losowy wybór" in content
    assert len(response.context["weights"]) == 4


def test_fault_list_links_to_forecast(manager_client):
    content = manager_client.get(reverse("maintenance:list")).content.decode()

    assert reverse("insights:faults") in content



@pytest.mark.django_db
def test_weak_model_is_flagged(manager_client):
    import datetime

    from django.utils import timezone

    from apps.insights.models import save_model

    save_model(
        TrainedModel.Kind.FAULT_RISK,
        {"features": ["uses_since_repair", "uses_last_14_days", "faults_last_90_days", "days_since_fault"],
         "weights": [1, 0, 0, 0], "mean": [0, 0, 0, 0], "std": [1, 1, 1, 1], "scale": 1, "bias": 0},
        {"lift": 0.9, "k": 1, "precision_at_k": 0.05, "base_rate": 0.06, "horizon_days": 7},
        10,
        timezone.make_aware(datetime.datetime(2026, 12, 2, 3, 0)),
    )

    response = manager_client.get(reverse("insights:faults"))

    assert response.context["weak"]
    assert "niewiele lepsza od losowej" in response.content.decode()
