from django.urls import reverse


def test_logout_by_get_is_refused_and_keeps_session(employee_client):
    assert employee_client.get(reverse("accounts:logout")).status_code == 405
    assert employee_client.get(reverse("reservations:mine")).status_code == 200


def test_logged_in_user_skips_login_form(employee_client):
    response = employee_client.get(reverse("accounts:login"))

    assert response.status_code == 302
    assert response["Location"] == "/"


def test_security_buttons_say_what_they_do(employee_client):
    content = employee_client.get(reverse("accounts:security")).content.decode()

    assert "Włącz logowanie dwuetapowe</button>" in content
