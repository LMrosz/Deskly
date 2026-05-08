import datetime

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.reservations.models import Reservation, ReservationEvent
from apps.reservations.tests.factories import make_reservation


@pytest.mark.django_db
def test_kpi_page_is_for_office_managers_only(employee_client):
    response = employee_client.get(reverse("reports:kpi"))

    assert response.status_code == 403


@pytest.mark.django_db
def test_kpi_page_shows_last_30_days(manager_client, set_now):
    reservation = make_reservation(date=datetime.date(2026, 11, 17))
    ReservationEvent.objects.create(
        reservation=reservation,
        from_status=Reservation.Status.ACTIVE,
        to_status=Reservation.Status.RELEASED,
        reason=ReservationEvent.Reason.NO_CHECK_IN,
        occurred_at=timezone.make_aware(datetime.datetime(2026, 11, 17, 10, 0)),
    )
    set_now(2026, 12, 2, 9, 0)

    response = manager_client.get(reverse("reports:kpi"))

    content = response.content.decode()
    assert response.status_code == 200
    assert "02.11.2026 – 01.12.2026" in content
    assert "100,0% (1 z 1)" in content
    assert "brak danych" in content


@pytest.mark.django_db
def test_kpi_page_accepts_custom_period(manager_client, set_now):
    set_now(2026, 12, 2, 9, 0)

    response = manager_client.get(
        reverse("reports:kpi"), {"start": "2026-11-16", "end": "2026-11-20"}
    )

    assert "16.11.2026 – 20.11.2026" in response.content.decode()


@pytest.mark.django_db
def test_kpi_page_rejects_reversed_period(manager_client, set_now):
    set_now(2026, 12, 2, 9, 0)

    response = manager_client.get(
        reverse("reports:kpi"), {"start": "2026-11-20", "end": "2026-11-16"}
    )

    content = response.content.decode()
    assert "Początek okresu musi być przed jego końcem." in content
    assert "02.11.2026 – 01.12.2026" in content


@pytest.mark.django_db
def test_kpi_page_compares_results_with_targets(manager_client, set_now, settings):
    settings.KPI_UNUSED_TARGET_PERCENT = 10
    reservation = make_reservation(date=datetime.date(2026, 11, 17))
    ReservationEvent.objects.create(
        reservation=reservation,
        from_status=Reservation.Status.ACTIVE,
        to_status=Reservation.Status.RELEASED,
        reason=ReservationEvent.Reason.NO_CHECK_IN,
        occurred_at=timezone.make_aware(datetime.datetime(2026, 11, 17, 10, 0)),
    )
    set_now(2026, 12, 2, 9, 0)

    content = manager_client.get(reverse("reports:kpi")).content.decode()

    assert "cel: najwyżej 10" in content
    assert "cel nieosiągnięty" in content


@pytest.mark.django_db
def test_kpi_page_shows_office_manager_section(manager_client, set_now):
    set_now(2026, 12, 2, 9, 0)

    content = manager_client.get(reverse("reports:kpi")).content.decode()

    assert "Naprawy zlecone w ciągu 1 dnia roboczego" in content
    assert "cel: co najmniej 95" in content


@pytest.mark.django_db
def test_kpi_page_shows_team_days(manager_client, set_now):
    set_now(2026, 12, 2, 9, 0)

    content = manager_client.get(reverse("reports:kpi")).content.decode()

    assert "Dni zespołowe z obecnością co najmniej 75" in content


@pytest.mark.django_db
def test_period_form_prefills_dates(manager_client, set_now):
    set_now(2026, 12, 2, 9, 0)

    content = manager_client.get(reverse("reports:kpi")).content.decode()

    assert 'value="2026-11-02"' in content
    assert 'value="2026-12-01"' in content


@pytest.mark.django_db
def test_kpi_page_in_english(manager_client, set_now):
    manager_client.cookies["django_language"] = "en"
    set_now(2026, 12, 2, 9, 0)

    content = manager_client.get(reverse("reports:kpi")).content.decode()

    assert "All working days" in content
    assert "KPI-1: unused bookings (target: at most 10" in content
    assert "no data" in content
