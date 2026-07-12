import datetime

from django.urls import reverse


def _post(client, **data):
    payload = {"language": "pl", "theme": "system", "email_reminders": "on", "preferred_arrival_time": ""}
    payload.update(data)
    return client.post(reverse("accounts:preferences"), payload)


def test_preferences_require_login(client, db):
    assert client.get(reverse("accounts:preferences")).status_code == 302


def test_preferences_show_current_choices(employee_client, employee):
    employee.preferred_arrival_time = datetime.time(8, 30)
    employee.save()
    employee_client.cookies["deskly_theme"] = "dark"

    form = employee_client.get(reverse("accounts:preferences")).context["form"]

    assert form["theme"].value() == "dark"
    assert form["preferred_arrival_time"].value() == "08:30"


def test_saving_preferences_updates_user(employee_client, employee):
    response = _post(employee_client, email_reminders="", preferred_arrival_time="08:15")

    assert response.status_code == 302
    employee.refresh_from_db()
    assert employee.email_reminders is False
    assert employee.preferred_arrival_time == datetime.time(8, 15)


def test_saving_preferences_sets_language_and_theme_cookies(employee_client, employee):
    response = _post(employee_client, language="en", theme="dark")

    employee.refresh_from_db()
    assert employee.language == "en"
    assert response.cookies["django_language"].value == "en"
    assert response.cookies["deskly_theme"].value == "dark"


def test_arrival_time_outside_allowed_hours_is_rejected(employee_client, employee):
    response = _post(employee_client, preferred_arrival_time="05:00")

    assert response.status_code == 200
    employee.refresh_from_db()
    assert employee.preferred_arrival_time is None


def test_unknown_theme_is_rejected(employee_client):
    assert _post(employee_client, theme="neon").status_code == 200


def test_account_pages_are_translated(employee_client):
    employee_client.cookies["django_language"] = "en"

    content = employee_client.get(reverse("accounts:preferences")).content.decode()

    assert "Settings" in content
    assert "usual arrival time" in content.lower()
