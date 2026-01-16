import datetime

import pytest
from django.utils import timezone

from apps.reservations.models import ImmutableRecordError, Reservation, ReservationEvent

from .factories import make_reservation


def make_event(reservation, **kwargs):
    defaults = {
        "to_status": Reservation.Status.ACTIVE,
        "reason": ReservationEvent.Reason.CREATED,
        "occurred_at": timezone.make_aware(
            datetime.datetime(2026, 11, 10, 12, 0, 5, 123456)
        ),
    }
    defaults.update(kwargs)
    return ReservationEvent.objects.create(reservation=reservation, **defaults)


@pytest.mark.django_db
def test_event_time_is_stored_with_one_second_precision():
    event = make_event(make_reservation())

    assert event.occurred_at.microsecond == 0
    assert event.occurred_at.second == 5


@pytest.mark.django_db
def test_event_cannot_be_changed():
    event = make_event(make_reservation())
    event.reason = ReservationEvent.Reason.CHECK_IN

    with pytest.raises(ImmutableRecordError):
        event.save()


@pytest.mark.django_db
def test_event_cannot_be_deleted():
    event = make_event(make_reservation())

    with pytest.raises(ImmutableRecordError):
        event.delete()


@pytest.mark.django_db
def test_reservation_with_events_cannot_be_deleted():
    from django.db.models import ProtectedError

    reservation = make_reservation()
    make_event(reservation)

    with pytest.raises(ProtectedError):
        reservation.delete()


@pytest.mark.django_db
def test_database_blocks_bulk_update_of_events():
    from django.db import DatabaseError, connection, transaction

    if connection.vendor != "postgresql":
        pytest.skip("Wyzwalacz działa w PostgreSQL (docker compose).")
    make_event(make_reservation())

    with pytest.raises(DatabaseError), transaction.atomic():
        ReservationEvent.objects.update(reason=ReservationEvent.Reason.CHECK_IN)
