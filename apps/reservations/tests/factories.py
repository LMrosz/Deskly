"""Proste funkcje tworzące obiekty testowe."""

import datetime

from apps.accounts.models import User
from apps.desks.models import Desk
from apps.reservations.models import Reservation


def make_user(username="p1", **kwargs):
    return User.objects.create_user(username=username, password="secret-pass-1", **kwargs)


def make_desk(code="B-12", **kwargs):
    return Desk.objects.create(code=code, **kwargs)


def make_reservation(user=None, desk=None, date=datetime.date(2026, 11, 17), **kwargs):
    return Reservation.objects.create(
        user=user or make_user(),
        desk=desk or make_desk(),
        date=date,
        **kwargs,
    )
