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


@pytest.mark.django_db
def test_creating_reservation_is_recorded(set_now):
    from apps.reservations.services import create_reservation

    from .factories import make_desk, make_user

    set_now(2026, 11, 10, 12, 0)

    reservation = create_reservation(
        make_user(), make_desk(), datetime.date(2026, 11, 17), datetime.time(9, 30)
    )

    event = reservation.events.get()
    assert (event.from_status, event.to_status, event.reason) == (
        "",
        Reservation.Status.ACTIVE,
        ReservationEvent.Reason.CREATED,
    )


@pytest.mark.django_db
def test_swapping_desk_is_recorded(set_now):
    from apps.reservations.services import swap_desk

    from .factories import make_desk

    set_now(2026, 11, 10, 12, 0)
    reservation = make_reservation()

    swap_desk(reservation, make_desk("Z-99"))

    event = reservation.events.get()
    assert event.reason == ReservationEvent.Reason.DESK_SWAPPED
    assert event.from_status == event.to_status == Reservation.Status.ACTIVE


@pytest.mark.django_db
def test_check_in_is_recorded_with_scan_time(set_now):
    from apps.reservations.services import check_in

    reservation = make_reservation(arrival_time=datetime.time(9, 30))
    set_now(2026, 11, 17, 9, 47)

    check_in(reservation.user, reservation.desk)

    event = reservation.events.get()
    assert (event.from_status, event.to_status, event.reason) == (
        Reservation.Status.ACTIVE,
        Reservation.Status.CONFIRMED,
        ReservationEvent.Reason.CHECK_IN,
    )
    assert f"{timezone.localtime(event.occurred_at):%H:%M}" == "09:47"


@pytest.mark.django_db
@pytest.mark.parametrize(
    "cancel_at, expected_status",
    [
        ((8, 40), Reservation.Status.CANCELLED_ON_TIME),
        ((9, 20), Reservation.Status.CANCELLED_LATE),
    ],
)
def test_cancellation_is_recorded(set_now, cancel_at, expected_status):
    from apps.reservations.services import cancel_reservation

    reservation = make_reservation(arrival_time=datetime.time(9, 0))
    set_now(2026, 11, 17, *cancel_at)

    cancel_reservation(reservation)

    event = reservation.events.get()
    assert event.reason == ReservationEvent.Reason.CANCELLED_BY_USER
    assert event.to_status == expected_status


@pytest.mark.django_db
def test_automatic_release_is_recorded(set_now):
    from apps.reservations.services import release_overdue_reservations

    reservation = make_reservation(arrival_time=datetime.time(9, 0))
    set_now(2026, 11, 17, 10, 0, 40)

    release_overdue_reservations()

    event = reservation.events.get()
    assert (event.from_status, event.to_status, event.reason) == (
        Reservation.Status.ACTIVE,
        Reservation.Status.RELEASED,
        ReservationEvent.Reason.NO_CHECK_IN,
    )


@pytest.mark.django_db
def test_deadline_postponement_is_recorded(set_now):
    from apps.monitoring.models import ServiceOutage
    from apps.reservations.services import process_deadlines

    reservation = make_reservation(arrival_time=datetime.time(9, 0))
    ServiceOutage.objects.create(
        started_at=timezone.make_aware(datetime.datetime(2026, 11, 17, 9, 50)),
        ended_at=timezone.make_aware(datetime.datetime(2026, 11, 17, 10, 10)),
    )
    set_now(2026, 11, 17, 10, 11)

    process_deadlines()
    process_deadlines()

    event = reservation.events.get()
    assert event.reason == ReservationEvent.Reason.DEADLINE_POSTPONED
    assert event.to_status == Reservation.Status.ACTIVE
