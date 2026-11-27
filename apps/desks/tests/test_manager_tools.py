import pytest
from django.urls import reverse

from apps.desks.models import Desk


@pytest.fixture
def desk(db):
    return Desk.objects.create(code="A-01")


def test_manager_regenerates_qr_code(manager_client, desk):
    old = desk.qr_token

    response = manager_client.post(reverse("desks:qr_regenerate", args=["A-01"]), follow=True)

    desk.refresh_from_db()
    assert desk.qr_token != old
    assert "stary już nie działa" in response.content.decode()


def test_employee_cannot_regenerate_qr_code(employee_client, desk):
    assert employee_client.post(reverse("desks:qr_regenerate", args=["A-01"])).status_code == 403


def test_desk_list_links_manager_tools(manager_client, desk):
    content = manager_client.get(reverse("desks:list")).content.decode()

    assert reverse("desks:layout") in content
    assert reverse("desks:qr_sheet") in content


def test_cleaning_list_ignores_unknown_parameters(manager_client):
    content = manager_client.get(reverse("maintenance:cleaning"), {"day": "2026-12-01"}).content.decode()

    assert "errorlist" not in content
