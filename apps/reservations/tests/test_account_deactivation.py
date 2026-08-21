import datetime

import pytest

from apps.reservations.models import Reservation, ReservationEvent
from apps.reservations.services import cancel_for_deactivated_user

from .factories import make_desk, make_reservation, make_user


@pytest.mark.django_db
def test_upcoming_active_reservations_are_released(set_now):
    set_now(2026, 11, 17, 7, 0)
    user = make_user("odchodzi")
    today = make_reservation(user=user, desk=make_desk("A-01"), date=datetime.date(2026, 11, 17))
    later = make_reservation(user=user, desk=make_desk("A-02"), date=datetime.date(2026, 11, 20))
    past = make_reservation(
        user=user, desk=make_desk("A-03"), date=datetime.date(2026, 11, 16),
        status=Reservation.Status.CONFIRMED,
    )
    other = make_reservation(desk=make_desk("A-04"), date=datetime.date(2026, 11, 20))

    assert cancel_for_deactivated_user(user) == 2

    for reservation in (today, later, past, other):
        reservation.refresh_from_db()
    assert today.status == later.status == Reservation.Status.CANCELLED_ON_TIME
    assert past.status == Reservation.Status.CONFIRMED
    assert other.status == Reservation.Status.ACTIVE
    assert ReservationEvent.objects.filter(
        reason=ReservationEvent.Reason.ACCOUNT_DEACTIVATED
    ).count() == 2
