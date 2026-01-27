import pytest
from django.urls import reverse

from apps.maintenance.models import FaultReport
from apps.reservations.tests.factories import make_desk, make_user


@pytest.mark.django_db
def test_fault_list_is_for_office_managers_only(employee_client):
    assert employee_client.get(reverse("maintenance:list")).status_code == 403


@pytest.mark.django_db
def test_fault_list_shows_only_open_reports(manager_client):
    reporter = make_user("p1")
    FaultReport.objects.create(desk=make_desk("B-12"), reported_by=reporter, description="Monitor")
    FaultReport.objects.create(
        desk=make_desk("B-14"),
        reported_by=reporter,
        description="Krzesło",
        status=FaultReport.Status.RESOLVED,
    )

    content = manager_client.get(reverse("maintenance:list")).content.decode()

    assert "B-12" in content
    assert "B-14" not in content
