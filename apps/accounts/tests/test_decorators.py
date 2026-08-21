import pytest
from django.contrib.auth.models import AnonymousUser

from apps.accounts.decorators import can_manage_office, can_manage_users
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


@pytest.mark.django_db
@pytest.mark.parametrize(
    "role, allowed",
    [
        (User.Role.EMPLOYEE, False),
        (User.Role.TEAM_LEAD, False),
        (User.Role.OFFICE_MANAGER, True),
        (User.Role.MANAGEMENT, True),
    ],
)
def test_statistics_access_by_role(role, allowed):
    from apps.accounts.decorators import can_view_statistics

    user = User.objects.create_user(f"u-{role}", role=role)

    assert can_view_statistics(user) is allowed


@pytest.mark.django_db
def test_only_staff_can_manage_users():
    assert can_manage_users(User(username="a", is_staff=True))
    assert not can_manage_users(User(username="b", role=User.Role.OFFICE_MANAGER))
    assert not can_manage_users(AnonymousUser())
