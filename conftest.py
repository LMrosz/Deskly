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


@pytest.fixture
def set_now(monkeypatch):
    """Ustawia zegar aplikacji, np. set_now(2026, 11, 17, 9, 47)."""
    import datetime

    from django.utils import timezone

    def _set(*args):
        moment = timezone.make_aware(datetime.datetime(*args))
        monkeypatch.setattr("apps.core.clock.now", lambda: moment)
        return moment

    return _set
