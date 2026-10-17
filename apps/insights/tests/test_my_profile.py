import datetime

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.insights.models import EmployeeProfile

NOW = timezone.make_aware(datetime.datetime(2026, 12, 2, 3, 0))


def make_profile(user):
    return EmployeeProfile.objects.create(
        user=user,
        segment="books_ahead",
        features={"no_show_rate": 0.3, "arrival_hour": 8.5, "bookings_per_week": 2.5},
        no_show_risk=0.27,
        computed_at=NOW,
    )


def test_profile_page_always_shows_privacy_notice(employee_client):
    content = employee_client.get(reverse("insights:me")).content.decode()

    assert "art. 6 ust. 1 lit. f RODO" in content
    assert "art. 22 RODO" in content
    assert reverse("insights:object") in content


def test_employee_sees_own_profile_explained(employee_client, employee):
    make_profile(employee)

    content = employee_client.get(reverse("insights:me")).content.decode()

    assert "Rezerwuje na zapas" in content
    assert "27%" in content and "30%" in content and "8:30" in content


def test_objection_deletes_profile_at_once(employee_client, employee):
    make_profile(employee)

    response = employee_client.post(reverse("insights:object"), follow=True)

    employee.refresh_from_db()
    assert employee.objects_to_profiling
    assert not EmployeeProfile.objects.exists()
    assert reverse("insights:withdraw_objection") in response.content.decode()


def test_objection_can_be_withdrawn(employee_client, employee):
    employee_client.post(reverse("insights:object"))

    employee_client.post(reverse("insights:withdraw_objection"))

    employee.refresh_from_db()
    assert not employee.objects_to_profiling


def test_controller_from_settings(employee_client, settings):
    settings.DATA_CONTROLLER = "Firma X sp. z o.o."
    settings.PRIVACY_CONTACT = "iod@example.com"

    content = employee_client.get(reverse("insights:me")).content.decode()

    assert "Firma X sp. z o.o." in content and "iod@example.com" in content


def test_disabled_profiling_offers_no_objection(employee_client, settings):
    settings.PROFILING_ENABLED = False

    content = employee_client.get(reverse("insights:me")).content.decode()

    assert "wyłączone" in content
    assert reverse("insights:object") not in content


def test_objecting_requires_post(employee_client):
    assert employee_client.get(reverse("insights:object")).status_code == 405



def test_features_follow_fixed_order(employee_client, employee):
    EmployeeProfile.objects.create(
        user=employee, segment="regular", computed_at=NOW,
        features={"team_day_share": 0.1, "bookings_per_week": 2.0, "arrival_hour": 9.0},
    )

    rows = employee_client.get(reverse("insights:me")).context["rows"]

    assert [row["mine"] for row in rows] == ["2,0", "9:00", "10%"]
