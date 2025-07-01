import pytest

from apps.accounts.models import User


@pytest.fixture
def employee(db):
    return User.objects.create_user(username="kasia", password="secret-pass-1")


@pytest.fixture
def employee_client(client, employee):
    client.force_login(employee)
    return client


@pytest.fixture
def office_manager(db):
    return User.objects.create_user(
        username="zarzadca", password="secret-pass-1", role=User.Role.OFFICE_MANAGER
    )


@pytest.fixture
def manager_client(client, office_manager):
    client.force_login(office_manager)
    return client
