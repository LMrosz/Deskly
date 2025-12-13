import datetime

import pytest
from django.utils import timezone

from apps.monitoring.models import ServiceOutage
from apps.reservations.services.release import postpone_deadlines_after_outages

from .factories import make_desk, make_reservation, make_user

TEST_DAY = datetime.date(2026, 11, 17)


def at(hour, minute):
    return timezone.make_aware(datetime.datetime(2026, 11, 17, hour, minute))


def reservation_with_deadline(code, hour, minute):
    """Przyjście 60 minut przed terminem."""
    return make_reservation(
        user=make_user(f"user-{code}"),
        desk=make_desk(code),
        date=TEST_DAY,
        arrival_time=datetime.time(hour - 1, minute),
    )


@pytest.mark.django_db
def test_deadline_during_outage_moves_to_restoration_plus_15(set_now):
    reservation = reservation_with_deadline("B-12", 10, 0)
    ServiceOutage.objects.create(started_at=at(9, 50), ended_at=at(10, 10))
    set_now(2026, 11, 17, 10, 11)

    postponed = postpone_deadlines_after_outages()

    reservation.refresh_from_db()
    assert postponed == [reservation]
    assert reservation.confirmation_deadline == at(10, 25)


@pytest.mark.django_db
def test_deadline_within_15_minutes_after_outage_is_postponed(set_now):
    reservation = reservation_with_deadline("B-12", 10, 20)
    ServiceOutage.objects.create(started_at=at(9, 50), ended_at=at(10, 10))
    set_now(2026, 11, 17, 10, 11)

    postpone_deadlines_after_outages()

    reservation.refresh_from_db()
    assert reservation.confirmation_deadline == at(10, 25)


@pytest.mark.django_db
def test_deadline_far_from_outage_is_unchanged(set_now):
    reservation = reservation_with_deadline("B-12", 11, 0)
    ServiceOutage.objects.create(started_at=at(9, 50), ended_at=at(10, 10))
    set_now(2026, 11, 17, 10, 11)

    assert postpone_deadlines_after_outages() == []
    reservation.refresh_from_db()
    assert reservation.confirmation_deadline == at(11, 0)


@pytest.mark.django_db
def test_postponing_twice_does_not_report_again(set_now):
    reservation_with_deadline("B-12", 10, 0)
    ServiceOutage.objects.create(started_at=at(9, 50), ended_at=at(10, 10))
    set_now(2026, 11, 17, 10, 11)

    postpone_deadlines_after_outages()

    assert postpone_deadlines_after_outages() == []


@pytest.mark.django_db
def test_nothing_is_released_during_ongoing_outage(set_now):
    from apps.reservations.models import Reservation
    from apps.reservations.services import release_overdue_reservations

    reservation = reservation_with_deadline("B-12", 10, 0)
    ServiceOutage.objects.create(started_at=at(9, 50))
    set_now(2026, 11, 17, 10, 5)

    assert release_overdue_reservations() == []
    reservation.refresh_from_db()
    assert reservation.status == Reservation.Status.ACTIVE


@pytest.mark.django_db
def test_deadline_before_ongoing_outage_is_still_released(set_now):
    from apps.reservations.services import release_overdue_reservations

    reservation = reservation_with_deadline("B-12", 9, 30)
    ServiceOutage.objects.create(started_at=at(9, 50))
    set_now(2026, 11, 17, 9, 55)

    assert release_overdue_reservations() == [reservation]
