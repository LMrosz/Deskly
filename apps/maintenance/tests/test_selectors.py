import datetime

import pytest
from django.utils import timezone

from apps.maintenance.selectors import used_desks
from apps.reservations.models import Reservation, ReservationEvent
from apps.reservations.tests.factories import make_desk, make_reservation, make_user

TUESDAY = datetime.date(2026, 11, 17)


@pytest.mark.django_db
def test_only_desks_with_check_in_need_cleaning():
    used = make_reservation(user=make_user("p1"), desk=make_desk("B-12"))
    ReservationEvent.objects.create(
        reservation=used,
        from_status=Reservation.Status.ACTIVE,
        to_status=Reservation.Status.CONFIRMED,
        reason=ReservationEvent.Reason.CHECK_IN,
        occurred_at=timezone.make_aware(datetime.datetime(2026, 11, 17, 9, 0)),
    )
    make_reservation(user=make_user("p2"), desk=make_desk("B-14"))  # bez check-in
    make_desk("B-16")  # bez rezerwacji

    assert [desk.code for desk in used_desks(TUESDAY)] == ["B-12"]
    assert list(used_desks(TUESDAY + datetime.timedelta(days=1))) == []
