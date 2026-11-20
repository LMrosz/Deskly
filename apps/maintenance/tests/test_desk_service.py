import pytest
from django.urls import reverse

from apps.desks.models import Desk
from apps.maintenance.models import FaultReport
from apps.reservations.tests.factories import make_desk, make_user


@pytest.fixture
def broken(db):
    desk = make_desk("D-08")
    reporter = make_user("reporter")
    first = FaultReport.objects.create(desk=desk, reported_by=reporter, description="Monitor")
    second = FaultReport.objects.create(desk=desk, reported_by=reporter, description="Krzesło")
    Desk.objects.filter(pk=desk.pk).update(status=Desk.Status.OUT_OF_ORDER)
    return desk, first, second


def test_manager_can_return_desk_without_closing_reports(manager_client, broken):
    desk, first, second = broken

    response = manager_client.post(reverse("maintenance:enable_desk", args=[desk.code]), follow=True)

    desk.refresh_from_db()
    assert desk.is_operational
    assert FaultReport.objects.filter(status__in=FaultReport.OPEN_STATUSES).count() == 2
    assert "znów można rezerwować" in response.content.decode()


def test_enable_redirects_back_to_desk_page_only_on_same_site(manager_client, broken):
    desk = broken[0]
    url = reverse("maintenance:enable_desk", args=[desk.code])

    assert manager_client.post(url, {"next": desk.get_absolute_url()})["Location"] == desk.get_absolute_url()
    assert manager_client.post(url, {"next": "https://evil.example/"})["Location"] == reverse("maintenance:list")


def test_employees_cannot_return_desks(employee_client, broken):
    assert employee_client.post(reverse("maintenance:enable_desk", args=[broken[0].code])).status_code == 403


def test_fault_list_shows_disabled_state_and_restore_button(manager_client, broken):
    content = manager_client.get(reverse("maintenance:list")).content.decode()

    assert "stanowisko wyłączone" in content
    assert reverse("maintenance:enable_desk", args=["D-08"]) in content
    assert 'data-confirm="resolve-fault"' in content


def test_resolving_one_of_two_reports_says_desk_stays_off(manager_client, broken):
    desk, first, _second = broken

    response = manager_client.post(reverse("maintenance:resolve", args=[first.pk]), follow=True)

    assert "nadal wyłączone" in response.content.decode()


def test_resolving_last_report_says_desk_is_back(manager_client, broken):
    desk, first, second = broken
    manager_client.post(reverse("maintenance:resolve", args=[first.pk]))

    response = manager_client.post(reverse("maintenance:resolve", args=[second.pk]), follow=True)

    assert "można rezerwować" in response.content.decode()


def test_desk_page_offers_restore_to_managers(manager_client, broken):
    content = manager_client.get(broken[0].get_absolute_url()).content.decode()

    assert reverse("maintenance:enable_desk", args=["D-08"]) in content


def test_desk_page_hides_restore_from_employees(employee_client, broken):
    content = employee_client.get(broken[0].get_absolute_url()).content.decode()

    assert reverse("maintenance:enable_desk", args=["D-08"]) not in content
