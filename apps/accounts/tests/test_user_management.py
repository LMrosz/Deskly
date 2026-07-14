import pytest
from django.urls import reverse

from apps.accounts.models import User


@pytest.fixture
def admin_user(db):
    return User.objects.create_user(
        username="admin", password="secret-pass-1", is_staff=True, first_name="Ada", last_name="Admin"
    )


@pytest.fixture
def admin_client(client, admin_user):
    client.force_login(admin_user)
    return client


def test_user_list_is_forbidden_for_employees(employee_client):
    assert employee_client.get(reverse("accounts:users")).status_code == 403


def test_user_list_is_forbidden_for_office_manager(manager_client):
    assert manager_client.get(reverse("accounts:users")).status_code == 403


def test_admin_sees_users(admin_client, employee):
    content = admin_client.get(reverse("accounts:users")).content.decode()

    assert "kasia" in content
    assert "Ada Admin" in content


def test_user_list_is_paginated(admin_client, settings):
    settings.USERS_PAGE_SIZE = 2
    for number in range(3):
        User.objects.create_user(username=f"osoba-{number}")

    response = admin_client.get(reverse("accounts:users"))

    assert len(response.context["page"]) == 2
    assert response.context["page"].paginator.num_pages == 2
