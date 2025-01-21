from django.urls import reverse


def test_home_page_returns_ok(client):
    response = client.get(reverse("core:home"))

    assert response.status_code == 200


def test_home_page_shows_welcome_text(client):
    response = client.get(reverse("core:home"))

    assert "Witaj w FlexDesk" in response.content.decode()
