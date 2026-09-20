import pytest
from django.urls import reverse

from apps.desks.models import Desk, Zone


@pytest.fixture
def desks(db):
    return [Desk.objects.create(code=f"A-{n}") for n in range(3)]


def post(client, desks, cells, **extra):
    data = {}
    for desk, (x, y, r) in zip(desks, cells):
        data.update({f"x-{desk.pk}": x, f"y-{desk.pk}": y, f"r-{desk.pk}": r})
    data.update(extra)
    return client.post(reverse("desks:layout"), data)


def test_employee_cannot_edit_layout(employee_client):
    assert employee_client.get(reverse("desks:layout")).status_code == 403


def test_editor_prefills_automatic_positions(manager_client, desks):
    response = manager_client.get(reverse("desks:layout"))

    form = response.context["form"]
    assert [form[f"x-{d.pk}"].initial for d in desks] == [0, 1, 2]
    assert response.context["plan"].has_auto


def test_manager_saves_positions(manager_client, desks):
    response = post(manager_client, desks, [(3, 1, 90), (0, 0, 0), ("", "", 0)])

    assert response.status_code == 302
    first, second, third = (Desk.objects.get(pk=d.pk) for d in desks)
    assert (first.map_x, first.map_y, first.map_rotation) == (3, 1, 90)
    assert (second.map_x, second.map_y) == (0, 0)
    assert not third.has_map_position


def test_two_desks_cannot_share_a_cell(manager_client, desks):
    response = post(manager_client, desks, [(1, 1, 0), (1, 1, 0), (2, 2, 0)])

    assert response.status_code == 200
    assert "A-0, A-1" in response.content.decode()
    assert not Desk.objects.get(pk=desks[0].pk).has_map_position


def test_column_without_row_is_rejected(manager_client, desks):
    response = post(manager_client, desks, [(1, "", 0), (2, 2, 0), (3, 3, 0)])

    assert response.status_code == 200
    assert Desk.objects.filter(map_x__isnull=False).count() == 0


def test_reset_returns_zone_to_automatic_grid(manager_client, desks):
    zone = Zone.objects.create(name="B")
    other = Desk.objects.create(code="B-1", zone=zone, map_x=5, map_y=5)
    Desk.objects.filter(zone=None).update(map_x=1, map_y=1)

    manager_client.post(reverse("desks:layout") + "?zone=none", {"reset": "1"})

    assert not Desk.objects.filter(zone=None, map_x__isnull=False).exists()
    other.refresh_from_db()
    assert other.has_map_position


def test_saved_layout_is_used_on_office_map(manager_client, desks):
    post(manager_client, desks, [(2, 0, 0), (0, 0, 0), (1, 0, 90)])

    plan = manager_client.get(reverse("reservations:map")).context["plan"]

    assert [(p.desk.code, p.x, p.rotation) for p in plan.placements] == [("A-1", 0, 0), ("A-2", 1, 90), ("A-0", 2, 0)]
