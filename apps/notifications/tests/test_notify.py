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
