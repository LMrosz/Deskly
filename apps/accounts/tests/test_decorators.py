import pytest

from apps.accounts.decorators import can_manage_office
from apps.accounts.models import User


@pytest.mark.django_db
def test_employee_cannot_manage_office(employee):
    assert not can_manage_office(employee)


@pytest.mark.django_db
def test_office_manager_can_manage_office():
    manager = User.objects.create_user(
        username="zarzadca", password="secret-pass-1", role=User.Role.OFFICE_MANAGER
    )

    assert can_manage_office(manager)


@pytest.mark.django_db
def test_staff_member_can_manage_office():
    admin = User.objects.create_user(
        username="admin", password="secret-pass-1", is_staff=True
    )

    assert can_manage_office(admin)
