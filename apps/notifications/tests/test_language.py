import datetime

import pytest
from django.core import mail

from apps.notifications import notify
from apps.reservations.tests.factories import make_reservation, make_user


@pytest.mark.django_db
@pytest.mark.parametrize(
    "language, subject, phrase",
    [
        ("pl", "Rezerwacja stanowiska B-12 została zwolniona", "zwolniona automatycznie o"),
        ("en", "Your booking of desk B-12 was released", "was released automatically at"),
    ],
)
def test_email_in_recipient_language(language, subject, phrase):
    user = make_user("p1", email="kasia@example.com", first_name="Kasia", language=language)
    reservation = make_reservation(user=user, arrival_time=datetime.time(9, 0))

    notify.reservation_released(reservation)

    message = mail.outbox[0]
    assert subject in message.subject
    assert phrase in message.body
    assert message.body.splitlines()[0] in ("Cześć Kasia,", "Hi Kasia,")
