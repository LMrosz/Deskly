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
