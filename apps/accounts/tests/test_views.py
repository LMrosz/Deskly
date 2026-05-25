import pytest
from django.urls import reverse


def test_login_page_returns_ok(client):
    response = client.get(reverse("accounts:login"))

    assert response.status_code == 200


@pytest.mark.django_db
def test_login_with_valid_credentials_redirects_home(client, employee):
    response = client.post(
        reverse("accounts:login"),
        {"username": "kasia", "password": "secret-pass-1"},
    )

    assert response.status_code == 302
    assert response.url == reverse("core:home")


@pytest.mark.django_db
def test_login_with_wrong_password_shows_form_again(client, employee):
    response = client.post(
        reverse("accounts:login"),
        {"username": "kasia", "password": "wrong"},
    )

    assert response.status_code == 200
    assert "_auth_user_id" not in client.session


def test_logout_logs_user_out(employee_client):
    response = employee_client.post(reverse("accounts:logout"))

    assert response.status_code == 302
    assert "_auth_user_id" not in employee_client.session


def test_login_page_shows_configured_site_name(client, settings):
    settings.SITE_NAME = "Biuro Testowe"

    content = client.get(reverse("accounts:login")).content.decode()

    assert "Biuro Testowe" in content
    assert "testserver" not in content
