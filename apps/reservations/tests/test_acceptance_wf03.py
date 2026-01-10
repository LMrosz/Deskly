"""Kryteria akceptacji WF-03 – Automatyczne zwolnienie (analiza, punkt 3.3)."""

import datetime

import pytest
from django.core import mail
from django.utils import timezone

from apps.monitoring.models import ServiceOutage
from apps.reservations.models import Reservation
from apps.reservations.selectors import free_desks
from apps.reservations.services import cancel_reservation
from apps.reservations.tasks import release_overdue_reservations_task

from .factories import make_desk, make_reservation, make_user

TEST_DAY = datetime.date(2026, 11, 17)


def at(hour, minute):
    return timezone.make_aware(datetime.datetime(2026, 11, 17, hour, minute))


@pytest.mark.django_db
def test_correct_scenario_release_by_10_01(set_now):
    """Przyjście 9:00, brak check-in: do 10:01 status „zwolniona automatycznie”,
    B-12 na liście wolnych, P1 dostaje powiadomienie."""
    p1 = make_user("p1", email="kasia@example.com")
    b12 = make_desk("B-12")
    reservation = make_reservation(
        user=p1, desk=b12, date=TEST_DAY, arrival_time=datetime.time(9, 0)
    )

    # Celery Beat uruchamia zadanie co minutę; pierwsze uruchomienie po 10:00:00
    # wypada najpóźniej o 10:01:00.
    set_now(2026, 11, 17, 10, 0, 40)
    release_overdue_reservations_task.delay()

    reservation.refresh_from_db()
    assert reservation.status == Reservation.Status.RELEASED
    assert b12 in free_desks(TEST_DAY)
    assert mail.outbox[0].to == ["kasia@example.com"]


@pytest.mark.django_db
def test_exception_outage_rb09(set_now):
    """3 rezerwacje z terminem 10:00, check-in niedostępny 9:50–10:10:
    o 10:00 żadna nie jest zwalniana, termin zmienia się na 10:25."""
    reservations = [
        make_reservation(
            user=make_user(f"p{number}"),
            desk=make_desk(f"B-0{number}"),
            date=TEST_DAY,
            arrival_time=datetime.time(9, 0),
        )
        for number in range(1, 4)
    ]
    outage = ServiceOutage.objects.create(started_at=at(9, 50))

    set_now(2026, 11, 17, 10, 0)
    release_overdue_reservations_task.delay()

    for reservation in reservations:
        reservation.refresh_from_db()
        assert reservation.status == Reservation.Status.ACTIVE

    outage.ended_at = at(10, 10)
    outage.save()
    set_now(2026, 11, 17, 10, 11)
    release_overdue_reservations_task.delay()

    for reservation in reservations:
        reservation.refresh_from_db()
        assert reservation.status == Reservation.Status.ACTIVE
        assert reservation.confirmation_deadline == at(10, 25)

    set_now(2026, 11, 17, 10, 25)
    release_overdue_reservations_task.delay()

    assert Reservation.objects.filter(status=Reservation.Status.RELEASED).count() == 3


@pytest.mark.django_db
@pytest.mark.parametrize(
    "cancel_at, expected_status",
    [
        ((8, 40), Reservation.Status.CANCELLED_ON_TIME),
        ((9, 20), Reservation.Status.CANCELLED_LATE),
    ],
)
def test_exception_cancellation_and_kpi(set_now, cancel_at, expected_status):
    """Przyjście 9:00. Anulowanie 8:40 – „w terminie”, bez powiadomienia
    o zwolnieniu o 10:00. Anulowanie 9:20 – „po terminie” (niewykorzystana)."""
    p1 = make_user("p1", email="kasia@example.com")
    reservation = make_reservation(
        user=p1, desk=make_desk("B-12"), date=TEST_DAY, arrival_time=datetime.time(9, 0)
    )

    set_now(2026, 11, 17, *cancel_at)
    cancel_reservation(reservation)
    set_now(2026, 11, 17, 10, 0)
    release_overdue_reservations_task.delay()

    reservation.refresh_from_db()
    assert reservation.status == expected_status
    assert mail.outbox == []
