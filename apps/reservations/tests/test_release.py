import datetime

import pytest

from apps.reservations.models import Reservation
from apps.reservations.selectors import free_desks
from apps.reservations.services import release_overdue_reservations

from .factories import make_desk, make_reservation, make_user

TEST_DAY = datetime.date(2026, 11, 17)


@pytest.fixture
def nine_o_clock():
    """Aktywna rezerwacja B-12, przyjście 9:00, termin potwierdzenia 10:00."""
    return make_reservation(
        user=make_user("p1"),
        desk=make_desk("B-12"),
        date=TEST_DAY,
        arrival_time=datetime.time(9, 0),
    )


@pytest.mark.django_db
def test_reservation_is_not_released_before_deadline(set_now, nine_o_clock):
    set_now(2026, 11, 17, 9, 59, 59)

    assert release_overdue_reservations() == []
    nine_o_clock.refresh_from_db()
    assert nine_o_clock.status == Reservation.Status.ACTIVE


@pytest.mark.django_db
def test_reservation_is_released_at_deadline(set_now, nine_o_clock):
    set_now(2026, 11, 17, 10, 0, 0)

    released = release_overdue_reservations()

    nine_o_clock.refresh_from_db()
    assert released == [nine_o_clock]
    assert nine_o_clock.status == Reservation.Status.RELEASED


@pytest.mark.django_db
def test_released_desk_becomes_free(set_now, nine_o_clock):
    set_now(2026, 11, 17, 10, 0, 30)

    release_overdue_reservations()

    assert nine_o_clock.desk in free_desks(TEST_DAY)


@pytest.mark.django_db
def test_confirmed_reservation_is_never_released(set_now, nine_o_clock):
    nine_o_clock.status = Reservation.Status.CONFIRMED
    nine_o_clock.save()
    set_now(2026, 11, 17, 12, 0)

    assert release_overdue_reservations() == []


@pytest.mark.django_db
def test_release_handles_many_reservations_at_once(set_now):
    for number in range(1, 51):
        make_reservation(
            user=make_user(f"p{number}"),
            desk=make_desk(f"A-{number:02}"),
            date=TEST_DAY,
            arrival_time=datetime.time(9, 0),
        )
    set_now(2026, 11, 17, 10, 0)

    assert len(release_overdue_reservations()) == 50
    assert Reservation.objects.filter(status=Reservation.Status.RELEASED).count() == 50


@pytest.mark.django_db
def test_management_command_releases_overdue(set_now, nine_o_clock):
    from io import StringIO

    from django.core.management import call_command

    set_now(2026, 11, 17, 10, 1)
    out = StringIO()

    call_command("release_overdue_reservations", stdout=out)

    assert "Zwolniono rezerwacji: 1" in out.getvalue()


@pytest.mark.django_db
def test_celery_task_releases_overdue(set_now, nine_o_clock):
    from apps.reservations.tasks import release_overdue_reservations_task

    set_now(2026, 11, 17, 10, 1)

    assert release_overdue_reservations_task.delay().get() == {"postponed": 0, "released": 1}


@pytest.mark.django_db
def test_release_task_notifies_owner(set_now):
    from django.core import mail

    from apps.reservations.tasks import release_overdue_reservations_task

    make_reservation(
        user=make_user("p1", email="kasia@example.com"),
        desk=make_desk("B-12"),
        date=TEST_DAY,
        arrival_time=datetime.time(9, 0),
    )
    set_now(2026, 11, 17, 10, 0)

    release_overdue_reservations_task.delay()

    assert len(mail.outbox) == 1
    assert "zwolniona" in mail.outbox[0].subject
