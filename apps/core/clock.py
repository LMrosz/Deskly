"""Jedno źródło aktualnego czasu.

Reguły rezerwacji zależą od czasu (RB-03..RB-09). Cały kod pyta o czas przez
ten moduł, dzięki czemu w testach można go ustawić na dowolną chwilę.
"""

from django.utils import timezone


def now():
    return timezone.now()


def today():
    return timezone.localdate(now())


def localtime(value):
    return timezone.localtime(value)
