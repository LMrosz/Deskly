import pytest
from django.urls import reverse

from apps.accounts.models import User


@pytest.mark.django_db
def test_statistics_forbidden_for_employees(employee_client):
    assert employee_client.get(reverse("reports:statistics")).status_code == 403


@pytest.mark.django_db
def test_management_sees_statistics(client, set_now):
    from apps.reservations.tests.factories import make_desk

    client.force_login(User.objects.create_user("zarzad", role=User.Role.MANAGEMENT))
    make_desk("B-12")
    set_now(2026, 11, 20, 12, 0)

    response = client.get(
        reverse("reports:statistics"), {"start": "2026-11-16", "end": "2026-11-30"}
    )

    content = response.content.decode()
    assert response.status_code == 200
    assert "16.11.2026 – 19.11.2026" in content
    assert "Wolne nawet w szczycie" in content
    assert "czwartek" in content
