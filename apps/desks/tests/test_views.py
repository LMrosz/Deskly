import pytest
from django.urls import reverse

from apps.desks.models import Desk, Zone


@pytest.mark.django_db
def test_desk_list_shows_all_desks(employee_client):
    Desk.objects.create(code="B-12")
    Desk.objects.create(code="B-14")

    response = employee_client.get(reverse("desks:list"))

    content = response.content.decode()
    assert response.status_code == 200
    assert "B-12" in content
    assert "B-14" in content


@pytest.mark.django_db
def test_desk_list_shows_message_when_empty(employee_client):
    response = employee_client.get(reverse("desks:list"))

    assert "Brak stanowisk." in response.content.decode()


@pytest.mark.django_db
def test_desk_list_redirects_anonymous_user_to_login(client):
    response = client.get(reverse("desks:list"))

    assert response.status_code == 302
    assert response.url.startswith(reverse("accounts:login"))


@pytest.mark.django_db
def test_desk_list_is_paginated(employee_client, settings):
    settings.DESKS_PAGE_SIZE = 2
    for code in ["A-01", "A-02", "A-03"]:
        Desk.objects.create(code=code)

    first = employee_client.get(reverse("desks:list")).content.decode()
    second = employee_client.get(reverse("desks:list"), {"page": 2}).content.decode()

    assert "A-01" in first and "A-02" in first and "A-03" not in first
    assert "A-03" in second
    assert "Strona 2 z 2" in second


@pytest.mark.django_db
def test_desk_list_shows_desk_status(employee_client):
    Desk.objects.create(code="B-12", status=Desk.Status.OUT_OF_ORDER)

    response = employee_client.get(reverse("desks:list"))

    assert "niedostępne (usterka)" in response.content.decode()


@pytest.mark.django_db
def test_desk_list_shows_zone_without_extra_queries(
    employee_client, django_assert_max_num_queries
):
    zone = Zone.objects.create(name="Piętro 2")
    for number in range(1, 11):
        Desk.objects.create(code=f"B-{number:02}", zone=zone)

    with django_assert_max_num_queries(6):
        response = employee_client.get(reverse("desks:list"))

    assert "B-01</a> (Piętro 2)" in response.content.decode()


@pytest.mark.django_db
def test_desk_list_filters_by_zone(employee_client):
    first_floor = Zone.objects.create(name="Piętro 1")
    second_floor = Zone.objects.create(name="Piętro 2")
    Desk.objects.create(code="A-01", zone=first_floor)
    Desk.objects.create(code="B-01", zone=second_floor)

    response = employee_client.get(reverse("desks:list"), {"zone": first_floor.pk})

    content = response.content.decode()
    assert "A-01" in content
    assert "B-01" not in content


@pytest.mark.django_db
def test_desk_list_ignores_invalid_zone_filter(employee_client):
    Desk.objects.create(code="A-01")

    response = employee_client.get(reverse("desks:list"), {"zone": "abc"})

    assert "A-01" in response.content.decode()


@pytest.mark.django_db
def test_desk_detail_shows_desk_information(employee_client):
    zone = Zone.objects.create(name="Piętro 2")
    desk = Desk.objects.create(code="B-12", zone=zone, description="Dwa monitory")

    response = employee_client.get(desk.get_absolute_url())

    content = response.content.decode()
    assert response.status_code == 200
    assert "Stanowisko B-12" in content
    assert "Piętro 2" in content
    assert "Dwa monitory" in content


@pytest.mark.django_db
def test_desk_detail_returns_404_for_unknown_desk(employee_client):
    response = employee_client.get(reverse("desks:detail", args=["X-99"]))

    assert response.status_code == 404


@pytest.mark.django_db
def test_desk_detail_requires_login(client):
    desk = Desk.objects.create(code="B-12")

    response = client.get(desk.get_absolute_url())

    assert response.status_code == 302


@pytest.mark.django_db
def test_scanning_qr_code_opens_check_in_page(employee_client):
    desk = Desk.objects.create(code="B-12")

    response = employee_client.get(desk.get_scan_url())

    assert response.status_code == 200
    assert "B-12" in response.content.decode()


@pytest.mark.django_db
def test_scanning_unknown_qr_code_returns_404(employee_client):
    response = employee_client.get(
        reverse("desks:scan", args=["00000000-0000-0000-0000-000000000000"])
    )

    assert response.status_code == 404


@pytest.mark.django_db
def test_office_manager_sees_desk_qr_code(manager_client):
    desk = Desk.objects.create(code="B-12")

    response = manager_client.get(reverse("desks:qr", args=["B-12"]))

    content = response.content.decode()
    assert response.status_code == 200
    assert "<svg" in content
    assert str(desk.qr_token) in content


@pytest.mark.django_db
def test_employee_cannot_see_desk_qr_code(employee_client):
    Desk.objects.create(code="B-12")

    response = employee_client.get(reverse("desks:qr", args=["B-12"]))

    assert response.status_code == 403


@pytest.mark.django_db
def test_desk_detail_shows_qr_link_to_office_manager(manager_client):
    desk = Desk.objects.create(code="B-12")

    response = manager_client.get(desk.get_absolute_url())

    assert reverse("desks:qr", args=["B-12"]) in response.content.decode()


@pytest.mark.django_db
def test_desk_detail_hides_qr_link_from_employee(employee_client):
    desk = Desk.objects.create(code="B-12")

    response = employee_client.get(desk.get_absolute_url())

    assert reverse("desks:qr", args=["B-12"]) not in response.content.decode()


@pytest.mark.django_db
def test_qr_sheet_shows_codes_for_one_page(manager_client, settings):
    settings.QR_PRINT_PAGE_SIZE = 2
    for code in ["A-01", "A-02", "A-03"]:
        Desk.objects.create(code=code)

    response = manager_client.get(reverse("desks:qr_sheet"))

    content = response.content.decode()
    assert content.count("<figure>") == 2
    assert "Strona 1 z 2" in content


@pytest.mark.django_db
def test_employee_cannot_open_qr_sheet(employee_client):
    response = employee_client.get(reverse("desks:qr_sheet"))

    assert response.status_code == 403


@pytest.mark.django_db
def test_desk_list_in_english(employee_client):
    employee_client.cookies["django_language"] = "en"
    Zone.objects.create(name="Piętro 1")

    content = employee_client.get(reverse("desks:list")).content.decode()

    assert "No desks." in content
    assert ">Filter<" in content


@pytest.mark.django_db
def test_qr_sheet_can_show_whole_zone_for_one_print(manager_client, settings):
    settings.QR_PRINT_PAGE_SIZE = 2
    for number in range(5):
        Desk.objects.create(code=f"Q-0{number}")

    paged = manager_client.get(reverse("desks:qr_sheet"))
    everything = manager_client.get(reverse("desks:qr_sheet"), {"all": "1"})

    assert len(paged.context["labels"]) == 2
    assert "all=1" in paged.content.decode()
    assert len(everything.context["labels"]) == 5
    assert "Drukuj 5 kodów" in everything.content.decode()
