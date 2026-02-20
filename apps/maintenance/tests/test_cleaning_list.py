import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_cleaning_list_is_for_office_managers_only(employee_client):
    assert employee_client.get(reverse("maintenance:cleaning")).status_code == 403


@pytest.mark.django_db
def test_cleaning_list_defaults_to_today(manager_client, set_now):
    set_now(2026, 11, 17, 18, 0)

    content = manager_client.get(reverse("maintenance:cleaning")).content.decode()

    assert "Stanowiska do sprzątania – 17.11.2026" in content
    assert "nie ma czego sprzątać" in content


@pytest.mark.django_db
def test_cleaning_list_for_chosen_day(manager_client, set_now):
    set_now(2026, 11, 17, 18, 0)

    response = manager_client.get(reverse("maintenance:cleaning"), {"date": "2026-11-16"})

    assert "16.11.2026" in response.content.decode()
