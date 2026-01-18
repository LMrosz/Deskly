import datetime

import pytest
from django.utils import timezone

from apps.reports.kpi import Ratio, recovered_capacity, unused_reservation_rate
from apps.reservations.models import Reservation, ReservationEvent
from apps.reservations.tests.factories import make_desk, make_reservation, make_user

Status = Reservation.Status
Reason = ReservationEvent.Reason

TUESDAY = datetime.date(2026, 11, 17)


def finish(reservation, to_status, reason):
    """Zapisuje zdarzenie końcowe tak, jak zrobiłby to serwis."""
    from_status = reservation.status
    reservation.status = to_status
    reservation.save(update_fields=["status"])
    return ReservationEvent.objects.create(
        reservation=reservation,
        from_status=from_status,
        to_status=to_status,
        reason=reason,
        occurred_at=timezone.make_aware(
            datetime.datetime.combine(reservation.date, datetime.time(10, 0))
        ),
    )


def booked(number, date=TUESDAY, desk=None):
    return make_reservation(
        user=make_user(f"p{number}-{date:%d}"),
        desk=desk or make_desk(f"B-{number}{date:%d}"),
        date=date,
    )


def test_percent_of_empty_ratio_is_none():
    assert Ratio(0, 0).percent is None
    assert Ratio(1, 8).percent == 12.5


@pytest.mark.django_db
def test_unused_rate_counts_released_and_late_cancellations():
    finish(booked(1), Status.CONFIRMED, Reason.CHECK_IN)
    finish(booked(2), Status.CONFIRMED, Reason.CHECK_IN)
    finish(booked(3), Status.RELEASED, Reason.NO_CHECK_IN)
    finish(booked(4), Status.CANCELLED_LATE, Reason.CANCELLED_BY_USER)
    finish(booked(5), Status.CANCELLED_ON_TIME, Reason.CANCELLED_BY_USER)
    finish(booked(6), Status.CANCELLED_DESK_FAULT, Reason.DESK_FAULT)
    booked(7)  # wciąż aktywna – nie ma jeszcze wyniku

    assert unused_reservation_rate([TUESDAY]) == Ratio(2, 4)


@pytest.mark.django_db
def test_unused_rate_only_counts_given_days():
    finish(booked(1), Status.RELEASED, Reason.NO_CHECK_IN)
    finish(booked(2, date=TUESDAY + datetime.timedelta(days=1)), Status.CONFIRMED, Reason.CHECK_IN)

    assert unused_reservation_rate([TUESDAY]) == Ratio(1, 1)


@pytest.mark.django_db
def test_recovered_capacity_counts_desks_taken_over_after_release():
    b12, b14 = make_desk("B-12"), make_desk("B-14")
    finish(booked(1, desk=b12), Status.RELEASED, Reason.NO_CHECK_IN)
    finish(booked(2, desk=b12), Status.CONFIRMED, Reason.CHECK_IN)
    finish(booked(3, desk=b14), Status.RELEASED, Reason.NO_CHECK_IN)
    booked(4, desk=b14)  # zarezerwowane po zwolnieniu, ale bez check-in

    assert recovered_capacity([TUESDAY]) == Ratio(1, 2)


@pytest.mark.django_db
def test_recovered_capacity_ignores_other_days():
    b12 = make_desk("B-12")
    finish(booked(1, desk=b12), Status.RELEASED, Reason.NO_CHECK_IN)
    finish(
        booked(2, desk=b12, date=TUESDAY + datetime.timedelta(days=1)),
        Status.CONFIRMED,
        Reason.CHECK_IN,
    )

    assert recovered_capacity([TUESDAY]) == Ratio(0, 1)
