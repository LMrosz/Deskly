import pytest
from django.urls import reverse

from apps.maintenance.models import FaultReport
from apps.reservations.tests.factories import make_desk


@pytest.mark.django_db
def test_employee_reports_fault(employee, employee_client):
    desk = make_desk("B-12")

    response = employee_client.post(
        reverse("maintenance:report", args=["B-12"]),
        {"description": "  Monitor nie działa "},
    )

    report = FaultReport.objects.get()
    assert response.status_code == 302
    assert response.url == desk.get_absolute_url()
    assert (report.desk, report.reported_by, report.description) == (
        desk,
        employee,
        "Monitor nie działa",
    )


@pytest.mark.django_db
def test_fault_description_is_required(employee_client):
    make_desk("B-12")

    response = employee_client.post(
        reverse("maintenance:report", args=["B-12"]), {"description": ""}
    )

    assert response.status_code == 200
    assert not FaultReport.objects.exists()


@pytest.mark.django_db
def test_reporting_requires_login(client):
    make_desk("B-12")

    response = client.get(reverse("maintenance:report", args=["B-12"]))

    assert response.status_code == 302
    assert "login" in response.url


@pytest.mark.django_db
def test_desk_page_and_scan_page_link_to_fault_form(employee_client):
    desk = make_desk("B-12")
    url = reverse("maintenance:report", args=["B-12"])

    assert url in employee_client.get(desk.get_absolute_url()).content.decode()
    assert url in employee_client.get(desk.get_scan_url()).content.decode()
