import datetime

from apps.core import clock


def test_clock_can_be_set_in_tests(set_now):
    set_now(2026, 11, 17, 9, 47)

    assert clock.today() == datetime.date(2026, 11, 17)
    assert clock.now().hour == 9


def test_clock_uses_local_timezone(set_now):
    set_now(2026, 11, 17, 0, 30)

    assert clock.today() == datetime.date(2026, 11, 17)
