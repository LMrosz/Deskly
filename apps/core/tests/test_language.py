import pytest
from django.urls import reverse


def test_polish_by_default_even_for_english_browser(client):
    response = client.get(reverse("core:home"), HTTP_ACCEPT_LANGUAGE="en-US,en")

    assert response["Content-Language"] == "pl"


def test_language_switch_sets_cookie(client):
    response = client.post(reverse("set_language"), {"language": "en", "next": "/desks/"})

    assert response.status_code == 302
    assert response.url == "/desks/"
    assert response.cookies["django_language"].value == "en"
    assert client.get(reverse("core:home"))["Content-Language"] == "en"


def test_unknown_language_cookie_falls_back_to_polish(client):
    client.cookies["django_language"] = "de"

    assert client.get(reverse("core:home"))["Content-Language"] == "pl"



def test_navigation_has_language_switch(client):
    content = client.get(reverse("core:home")).content.decode()

    assert reverse("set_language") in content
    assert '<html lang="pl"' in content
    assert 'value="en"' in content


def test_home_page_in_english(client):
    client.cookies["django_language"] = "en"

    content = client.get(reverse("core:home")).content.decode()

    assert '<html lang="en"' in content
    assert "Find a free desk" not in content  # tylko dla zalogowanych
    assert "Log in</a> to book a desk." in content
    assert ">Desks<" in content



@pytest.mark.django_db
def test_switching_language_is_saved_for_user(employee, employee_client):
    employee_client.post(reverse("set_language"), {"language": "en", "next": "/"})

    employee.refresh_from_db()
    assert employee.language == "en"


@pytest.mark.django_db
def test_saved_language_used_without_cookie(client, employee):
    employee.language = "en"
    employee.save()
    client.force_login(employee)

    assert client.get(reverse("core:home"))["Content-Language"] == "en"



def test_language_names_shown_in_their_own_language(client):
    content = client.get(reverse("core:home")).content.decode()

    assert 'title="English"' in content
    assert 'title="polski"' in content
    assert "angielski" not in content
