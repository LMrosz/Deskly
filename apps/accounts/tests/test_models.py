import pytest

from apps.accounts.models import User


@pytest.mark.django_db
def test_new_user_is_employee_by_default():
    user = User.objects.create_user(username="kasia", password="secret-pass-1")

    assert user.role == User.Role.EMPLOYEE
    assert user.is_employee


@pytest.mark.django_db
def test_office_manager_role():
    user = User.objects.create_user(
        username="zarzadca", password="secret-pass-1", role=User.Role.OFFICE_MANAGER
    )

    assert user.is_office_manager
    assert not user.is_employee


@pytest.mark.django_db
def test_team_lead_role():
    user = User.objects.create_user(
        username="kierownik", password="secret-pass-1", role=User.Role.TEAM_LEAD
    )

    assert user.is_team_lead
    assert not user.is_office_manager


@pytest.mark.django_db
def test_management_role():
    from apps.accounts.models import User

    user = User.objects.create_user("zarzad", role=User.Role.MANAGEMENT)

    assert user.is_management
    assert not user.is_office_manager


@pytest.mark.django_db
def test_reminders_are_on_by_default():
    assert User.objects.create_user(username="nowy").email_reminders is True


@pytest.mark.django_db
def test_user_has_no_two_factor_device_by_default():
    from apps.accounts.models import TwoFactorDevice

    user = User.objects.create_user(username="bez2fa")

    assert not TwoFactorDevice.objects.filter(user=user).exists()
