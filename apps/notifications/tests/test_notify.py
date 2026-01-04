import datetime

import pytest
from django.core import mail

from apps.notifications import notify
from apps.reservations.tests.factories import make_desk, make_reservation, make_user


@pytest.mark.django_db
def test_release_email_tells_owner_desk_and_time():
    user = make_user("p1", email="kasia@example.com", first_name="Kasia")
    reservation = make_reservation(
        user=user, desk=make_desk("B-12"), arrival_time=datetime.time(9, 0)
    )

    assert notify.reservation_released(reservation)

    message = mail.outbox[0]
    assert message.to == ["kasia@example.com"]
    assert "B-12" in message.subject
    assert "Cześć Kasia" in message.body
    assert "o 10:00" in message.body


@pytest.mark.django_db
def test_no_email_is_sent_to_user_without_address():
    reservation = make_reservation(user=make_user("p1", email=""))

    assert not notify.reservation_released(reservation)
    assert mail.outbox == []


@pytest.mark.django_db
def test_postponed_email_gives_new_deadline():
    user = make_user("p1", email="kasia@example.com")
    reservation = make_reservation(
        user=user, desk=make_desk("B-12"), arrival_time=datetime.time(9, 0)
    )

    notify.deadline_postponed(reservation)

    assert "Nowy termin: 10:00" in mail.outbox[0].body


@pytest.mark.django_db
def test_evening_reminder_contains_working_cancel_link(client, settings, set_now):
    settings.SITE_URL = "https://deskly.example.com"
    reservation = make_reservation(
        user=make_user("p1", email="tomasz@example.com"),
        desk=make_desk("B-12"),
        arrival_time=datetime.time(9, 30),
    )

    notify.evening_reminder(reservation)

    body = mail.outbox[0].body
    assert "przyjście 09:30" in body
    assert "do 10:30" in body
    link = next(line for line in body.splitlines() if line.startswith("https://"))
    set_now(2026, 11, 16, 18, 5)
    response = client.post(link.replace("https://deskly.example.com", ""))
    reservation.refresh_from_db()
    assert reservation.status == "cancelled_on_time"
    assert response.status_code == 200


@pytest.mark.django_db
def test_morning_reminder_warns_about_release():
    reservation = make_reservation(
        user=make_user("p1", email="tomasz@example.com"),
        desk=make_desk("B-12"),
        arrival_time=datetime.time(9, 30),
    )

    notify.morning_reminder(reservation)

    assert "zwolniona automatycznie" in mail.outbox[0].body
    assert "/reservations/cancel/" in mail.outbox[0].body
