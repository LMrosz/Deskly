import pytest
from django.urls import reverse


def test_home_page_returns_ok(client):
    response = client.get(reverse("core:home"))

    assert response.status_code == 200


def test_home_page_shows_welcome_text(client):
    response = client.get(reverse("core:home"))

    assert "Witaj w Deskly" in response.content.decode()


def test_site_name_can_be_configured(client, settings):
    settings.SITE_NAME = "Biuro Testowe"

    response = client.get(reverse("core:home"))

    assert "Witaj w Biuro Testowe" in response.content.decode()


@pytest.mark.django_db
def test_health_endpoint_reports_ok(client):
    response = client.get(reverse("core:health"))

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.django_db
def test_pages_use_project_stylesheet(client):
    assert "css/deskly.css" in client.get(reverse("core:home")).content.decode()
