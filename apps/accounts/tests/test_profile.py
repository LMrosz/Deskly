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
