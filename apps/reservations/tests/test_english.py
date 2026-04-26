"""Strony pracownika po przełączeniu na angielski."""

import pytest
from django.urls import reverse

from .factories import make_desk


@pytest.fixture
def english_client(employee_client):
    employee_client.cookies["django_language"] = "en"
    return employee_client


@pytest.mark.django_db
def test_my_bookings_in_english(english_client):
    content = english_client.get(reverse("reservations:mine")).content.decode()

    assert "You have no upcoming bookings." in content
    assert ">Confirm by<" in content


@pytest.mark.django_db
def test_scan_page_in_english(english_client):
    desk = make_desk("B-12")

    content = english_client.get(desk.get_scan_url()).content.decode()

    assert "Desk B-12" in content
    assert "confirm" in content
