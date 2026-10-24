import datetime

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.core.demo import DemoConfig, seed_demo
from apps.insights.models import TrainedModel, save_model
from apps.insights.training import train_all

NOW = timezone.make_aware(datetime.datetime(2026, 12, 2, 3, 0))


def test_employees_cannot_see_segments(employee_client):
    assert employee_client.get(reverse("insights:segments")).status_code == 403


@pytest.mark.django_db
def test_small_groups_are_hidden(manager_client, settings):
    settings.PROFILING_MIN_GROUP = 5
    mean = {"bookings_per_week": 3.0}
    save_model(TrainedModel.Kind.SEGMENTS, {}, {"regular": {"count": 12, "mean": mean},
                                               "books_ahead": {"count": 2, "mean": mean}}, 14, NOW)

    response = manager_client.get(reverse("insights:segments"))

    regular, small = response.context["groups"]
    assert regular["count"] == 12 and regular["features"]
    assert small["count"] is None and small["features"] == []
    assert "ukryte" in response.content.decode()


def test_page_shows_no_names(manager_client, set_now, settings):
    settings.PROFILING_HISTORY_DAYS = 120
    set_now(2026, 12, 2, 3, 0)
    seed_demo(DemoConfig(desks=60, users=80, zones=2, history_days=120, upcoming_days=5))
    train_all()
    from apps.accounts.models import User

    response = manager_client.get(reverse("insights:segments"))

    content = response.content.decode()
    assert response.context["forecast"]
    assert all(row["reservations"] >= row["expected"] for row in response.context["forecast"])
    for user in User.objects.filter(username__startswith="demo-p")[:30]:
        assert user.username not in content
        assert user.get_full_name() not in content


def test_statistics_page_links_to_segments(manager_client):
    content = manager_client.get(reverse("reports:statistics")).content.decode()

    assert reverse("insights:segments") in content
