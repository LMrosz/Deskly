from django.urls import reverse


def test_system_theme_by_default(client):
    content = client.get(reverse("core:home")).content.decode()

    assert "data-theme" not in content.split("<head>")[0]


def test_choosing_dark_theme_sets_cookie_and_attribute(client):
    response = client.post(reverse("core:set_theme"), {"theme": "dark", "next": "/desks/"})

    assert response.status_code == 302
    assert response.url == "/desks/"
    assert response.cookies["deskly_theme"].value == "dark"
    assert '<html lang="pl" data-theme="dark">' in client.get(reverse("core:home")).content.decode()


def test_unknown_theme_is_ignored(client):
    client.cookies["deskly_theme"] = "neon"

    response = client.post(reverse("core:set_theme"), {"theme": "neon"})

    assert "deskly_theme" not in response.cookies
    assert "data-theme" not in client.get(reverse("core:home")).content.decode().split("<head>")[0]


def test_external_redirect_is_blocked(client):
    response = client.post(
        reverse("core:set_theme"), {"theme": "light", "next": "https://evil.example/"}
    )

    assert response.url == reverse("core:home")


def test_theme_change_requires_post(client):
    assert client.get(reverse("core:set_theme")).status_code == 405



def test_navigation_has_theme_toggle(client):
    content = client.get(reverse("core:home")).content.decode()

    assert reverse("core:set_theme") in content
    assert 'value="dark"' in content
    assert 'value="light"' in content
    assert 'value="system"' not in content


def test_reset_to_system_offered_after_manual_choice(client):
    client.cookies["deskly_theme"] = "light"

    assert 'value="system"' in client.get(reverse("core:home")).content.decode()
