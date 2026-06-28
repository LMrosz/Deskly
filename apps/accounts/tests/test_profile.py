import pytest
from django.urls import reverse

from apps.teams.models import Team


def test_profile_requires_login(client, db):
    response = client.get(reverse("accounts:profile"))

    assert response.status_code == 302
    assert reverse("accounts:login") in response["Location"]


def test_profile_shows_account_details(client, employee):
    employee.first_name, employee.last_name = "Kasia", "Nowak"
    employee.email = "kasia@example.com"
    employee.save()
    client.force_login(employee)

    content = client.get(reverse("accounts:profile")).content.decode()

    assert "Kasia Nowak" in content
    assert "kasia@example.com" in content
    assert "pracownik" in content


@pytest.mark.django_db
def test_profile_lists_teams(client, employee, office_manager):
    team = Team.objects.create(name="Platforma", lead=office_manager)
    team.members.add(employee)
    client.force_login(employee)

    assert "Platforma" in client.get(reverse("accounts:profile")).content.decode()


def test_navigation_links_to_profile(client, employee):
    client.force_login(employee)

    assert reverse("accounts:profile") in client.get(reverse("core:home")).content.decode()


def test_user_updates_own_name_and_email(employee_client, employee):
    response = employee_client.post(
        reverse("accounts:profile_edit"),
        {"first_name": "Katarzyna", "last_name": "Nowak", "email": "k.nowak@example.com"},
    )

    assert response.status_code == 302
    employee.refresh_from_db()
    assert employee.get_full_name() == "Katarzyna Nowak"
    assert employee.email == "k.nowak@example.com"


def test_email_is_required_on_profile(employee_client, employee):
    response = employee_client.post(
        reverse("accounts:profile_edit"), {"first_name": "Kasia", "last_name": "", "email": ""}
    )

    assert response.status_code == 200
    employee.refresh_from_db()
    assert employee.first_name == ""


def test_profile_form_cannot_change_role(employee_client, employee):
    employee_client.post(
        reverse("accounts:profile_edit"),
        {"first_name": "", "last_name": "", "email": "k@example.com", "role": "management"},
    )

    employee.refresh_from_db()
    assert employee.role == "employee"


def test_user_changes_password_and_stays_logged_in(employee_client, employee):
    response = employee_client.post(
        reverse("accounts:password_change"),
        {
            "old_password": "secret-pass-1",
            "new_password1": "Nowe-haslo-2026",
            "new_password2": "Nowe-haslo-2026",
        },
    )

    assert response.status_code == 302
    employee.refresh_from_db()
    assert employee.check_password("Nowe-haslo-2026")
    assert employee_client.get(reverse("accounts:profile")).status_code == 200


def test_wrong_old_password_keeps_password(employee_client, employee):
    employee_client.post(
        reverse("accounts:password_change"),
        {
            "old_password": "zle",
            "new_password1": "Nowe-haslo-2026",
            "new_password2": "Nowe-haslo-2026",
        },
    )

    employee.refresh_from_db()
    assert employee.check_password("secret-pass-1")


def test_account_tabs_mark_current_page(employee_client):
    content = employee_client.get(reverse("accounts:preferences")).content.decode()

    assert f'href="{reverse("accounts:preferences")}" aria-current="page"' in content
    assert reverse("accounts:password_change") in content
