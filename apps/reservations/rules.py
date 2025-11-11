"""Reguły biznesowe rezerwacji, parametryzowane w ustawieniach."""

import datetime

from django.conf import settings


def _parse_time(value):
    return datetime.datetime.strptime(value, "%H:%M").time()


def default_arrival_time():
    return _parse_time(settings.ARRIVAL_TIME_DEFAULT)


def arrival_time_choices():
    """Dozwolone godziny przyjścia, np. 7:00, 7:15, ..., 14:00."""
    start = datetime.datetime.combine(
        datetime.date.min, _parse_time(settings.ARRIVAL_TIME_EARLIEST)
    )
    end = datetime.datetime.combine(
        datetime.date.min, _parse_time(settings.ARRIVAL_TIME_LATEST)
    )
    step = datetime.timedelta(minutes=settings.ARRIVAL_TIME_STEP_MINUTES)
    times = []
    current = start
    while current <= end:
        times.append(current.time())
        current += step
    return times


def is_valid_arrival_time(value):
    return value in arrival_time_choices()


def check_in_opens_at(date):
    """RB-04: check-in możliwy od tej chwili w dniu rezerwacji."""
    return datetime.datetime.combine(date, _parse_time(settings.CHECK_IN_EARLIEST))
