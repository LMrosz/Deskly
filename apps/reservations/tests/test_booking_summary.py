import datetime

import pytest

from apps.reservations.models import Reservation
from apps.reservations.selectors import booking_summary

from .factories import make_desk, make_reservation, make_user

TODAY = datetime.date(2026, 11, 17)


@pytest.mark.django_db
def test_summary_counts_upcoming_and_past_attendance():
    user = make_user("ola")
    status = Reservation.Status
    for days_ago, code, state in [
        (1, "A-01", status.CONFIRMED),
        (2, "A-02", status.CONFIRMED),
        (3, "A-03", status.RELEASED),
        (4, "A-04", status.CANCELLED_ON_TIME),
        (40, "A-05", status.RELEASED),
    ]:
        make_reservation(user=user, desk=make_desk(code), date=TODAY - datetime.timedelta(days=days_ago), status=state)
    soon = make_reservation(user=user, desk=make_desk("B-01"), date=TODAY + datetime.timedelta(days=1))
    make_reservation(user=user, desk=make_desk("B-02"), date=TODAY + datetime.timedelta(days=3))

    summary = booking_summary(user, TODAY)

    assert summary.next_reservation == soon
    assert summary.upcoming == 2
    assert (summary.past, summary.confirmed, summary.released) == (3, 2, 1)
    assert summary.confirmed_percent == 67


@pytest.mark.django_db
def test_summary_without_history_has_no_percent():
    assert booking_summary(make_user("nowy"), TODAY).confirmed_percent is None
