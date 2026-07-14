import datetime

import pytest

from apps.reservations.models import Reservation
from apps.reservations.services import claim_evening_reminders, claim_morning_reminders

from .factories import make_desk, make_reservation, make_user

TEST_DAY = datetime.date(2026, 11, 17)


def reservation(arrival=datetime.time(9, 30), code="B-12", **kwargs):
    return make_reservation(
        user=make_user(f"user-{code}"),
        desk=make_desk(code),
        date=TEST_DAY,
        arrival_time=arrival,
        **kwargs,
    )


@pytest.mark.django_db
def test_no_evening_reminders_before_18(set_now):
    set_now(2026, 11, 10, 12, 0)
    reservation()
    set_now(2026, 11, 16, 17, 59)

    assert claim_evening_reminders() == []


@pytest.mark.django_db
def test_evening_reminder_at_18_for_tomorrow(set_now):
    set_now(2026, 11, 10, 12, 0)
    booked = reservation()
    set_now(2026, 11, 16, 18, 0)

    assert claim_evening_reminders() == [booked]


@pytest.mark.django_db
def test_evening_reminder_is_sent_once(set_now):
    set_now(2026, 11, 10, 12, 0)
    reservation()
    set_now(2026, 11, 16, 18, 0)
    claim_evening_reminders()
    set_now(2026, 11, 16, 18, 1)

    assert claim_evening_reminders() == []


@pytest.mark.django_db
def test_reservation_made_after_18_gets_no_evening_reminder(set_now):
    set_now(2026, 11, 16, 19, 0)
    reservation()

    assert claim_evening_reminders() == []


@pytest.mark.django_db
def test_cancelled_reservation_gets_no_reminder(set_now):
    set_now(2026, 11, 10, 12, 0)
    reservation(status=Reservation.Status.CANCELLED_ON_TIME)
    set_now(2026, 11, 16, 18, 0)

    assert claim_evening_reminders() == []


@pytest.mark.django_db
def test_morning_reminder_60_minutes_before_arrival(set_now):
    set_now(2026, 11, 10, 12, 0)
    booked = reservation(arrival=datetime.time(9, 30))
    reservation(arrival=datetime.time(11, 0), code="B-14")

    set_now(2026, 11, 17, 8, 29)
    assert claim_morning_reminders() == []

    set_now(2026, 11, 17, 8, 30)
    assert claim_morning_reminders() == [booked]


@pytest.mark.django_db
def test_morning_reminder_is_sent_once(set_now):
    set_now(2026, 11, 10, 12, 0)
    reservation()
    set_now(2026, 11, 17, 8, 30)
    claim_morning_reminders()
    set_now(2026, 11, 17, 8, 31)

    assert claim_morning_reminders() == []


@pytest.mark.django_db
def test_morning_reminder_not_sent_after_deadline(set_now):
    set_now(2026, 11, 10, 12, 0)
    reservation(arrival=datetime.time(9, 0))
    set_now(2026, 11, 17, 10, 0)

    assert claim_morning_reminders() == []


@pytest.mark.django_db
def test_reminder_task_emails_due_reservations(set_now):
    from django.core import mail

    from apps.reservations.tasks import send_due_reminders_task

    set_now(2026, 11, 10, 12, 0)
    make_reservation(
        user=make_user("tomasz", email="tomasz@example.com"),
        desk=make_desk("B-12"),
        date=TEST_DAY,
    )
    set_now(2026, 11, 16, 18, 0)

    assert send_due_reminders_task.delay().get() == {"evening": 1, "morning": 0}
    assert mail.outbox[0].to == ["tomasz@example.com"]
    assert "Jutro" in mail.outbox[0].subject


@pytest.mark.django_db
def test_no_reminders_for_user_who_turned_them_off(set_now):
    set_now(2026, 11, 10, 12, 0)
    booked = reservation()
    booked.user.email_reminders = False
    booked.user.save()

    set_now(2026, 11, 16, 18, 0)
    assert claim_evening_reminders() == []
    set_now(2026, 11, 17, 8, 30)
    assert claim_morning_reminders() == []
