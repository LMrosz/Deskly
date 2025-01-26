import pytest
from django.urls import reverse

from desks.models import Desk


@pytest.mark.django_db
def test_desk_list_shows_all_desks(client):
    Desk.objects.create(code="B-12")
    Desk.objects.create(code="B-14")

    response = client.get(reverse("desks:list"))

    content = response.content.decode()
    assert response.status_code == 200
    assert "B-12" in content
    assert "B-14" in content


@pytest.mark.django_db
def test_desk_list_shows_message_when_empty(client):
    response = client.get(reverse("desks:list"))

    assert "Brak stanowisk." in response.content.decode()
