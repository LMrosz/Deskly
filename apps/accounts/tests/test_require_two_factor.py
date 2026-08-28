import pytest
from django.urls import reverse

from apps.accounts.models import TwoFactorDevice


@pytest.fixture
def required(settings):
    settings.REQUIRE_2FA_FOR_STAFF = True


def test_staff_without_device_is_sent_to_security_page(manager_client, required):
    response = manager_client.get(reverse("core:home"))

    assert response["Location"] == reverse("accounts:security")
    page = manager_client.get(reverse("accounts:security"))
    assert page.status_code == 200
    assert page.context["required"]


def test_staff_can_still_log_out(manager_client, required):
    response = manager_client.post(reverse("accounts:logout"))

    assert response["Location"] == reverse("accounts:login")


@pytest.mark.django_db
def test_staff_with_device_works_normally(manager_client, office_manager, required):
    TwoFactorDevice.objects.create(user=office_manager, secret="JBSWY3DPEHPK3PXP")

    assert manager_client.get(reverse("core:home")).status_code == 200


def test_employees_are_not_forced(employee_client, required):
    assert employee_client.get(reverse("core:home")).status_code == 200


def test_nobody_is_forced_by_default(manager_client):
    assert manager_client.get(reverse("core:home")).status_code == 200
