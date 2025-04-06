import pytest

from apps.accounts.models import User


@pytest.fixture
def employee(db):
    return User.objects.create_user(username="kasia", password="secret-pass-1")


@pytest.fixture
def employee_client(client, employee):
    client.force_login(employee)
    return client
