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


@pytest.mark.django_db
def test_manager_orders_repair_from_list(manager_client):
    report = FaultReport.objects.create(
        desk=make_desk("B-12"), reported_by=make_user("p1"), description="Monitor"
    )

    response = manager_client.post(reverse("maintenance:order", args=[report.pk]))

    report.refresh_from_db()
    assert response.status_code == 302
    assert report.status == FaultReport.Status.REPAIR_ORDERED


@pytest.mark.django_db
def test_manager_disables_desk_from_list(manager_client):
    from apps.desks.models import Desk

    report = FaultReport.objects.create(
        desk=make_desk("B-12"), reported_by=make_user("p1"), description="Monitor"
    )

    response = manager_client.post(reverse("maintenance:disable_desk", args=[report.pk]))

    assert response.status_code == 302
    assert Desk.objects.get().status == Desk.Status.OUT_OF_ORDER


@pytest.mark.django_db
def test_manager_resolves_fault_from_list(manager_client):
    report = FaultReport.objects.create(
        desk=make_desk("B-12"), reported_by=make_user("p1"), description="Monitor"
    )

    manager_client.post(reverse("maintenance:resolve", args=[report.pk]))

    report.refresh_from_db()
    assert report.status == FaultReport.Status.RESOLVED


@pytest.mark.django_db
def test_fault_list_in_english(manager_client):
    manager_client.cookies["django_language"] = "en"

    content = manager_client.get(reverse("maintenance:list")).content.decode()

    assert "Open fault reports" in content
    assert "No open reports." in content
