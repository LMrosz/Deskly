import datetime

from apps.reservations import rules


def test_default_arrival_time_is_nine():
    assert rules.default_arrival_time() == datetime.time(9, 0)


def test_arrival_times_cover_range_every_quarter_hour():
    choices = rules.arrival_time_choices()

    assert choices[0] == datetime.time(7, 0)
    assert choices[1] == datetime.time(7, 15)
    assert choices[-1] == datetime.time(14, 0)
    assert len(choices) == 29


def test_arrival_time_outside_range_is_invalid():
    assert not rules.is_valid_arrival_time(datetime.time(6, 45))
    assert not rules.is_valid_arrival_time(datetime.time(14, 15))


def test_arrival_time_off_step_is_invalid():
    assert not rules.is_valid_arrival_time(datetime.time(9, 10))


def test_arrival_time_range_is_configurable(settings):
    settings.ARRIVAL_TIME_EARLIEST = "08:00"
    settings.ARRIVAL_TIME_LATEST = "10:00"
    settings.ARRIVAL_TIME_STEP_MINUTES = 30

    assert rules.arrival_time_choices() == [
        datetime.time(8, 0),
        datetime.time(8, 30),
        datetime.time(9, 0),
        datetime.time(9, 30),
        datetime.time(10, 0),
    ]


def test_check_in_opens_at_seven_on_reservation_day():
    opens = rules.check_in_opens_at(datetime.date(2026, 11, 17))

    assert opens == datetime.datetime(2026, 11, 17, 7, 0)


def test_check_in_opening_is_configurable(settings):
    settings.CHECK_IN_EARLIEST = "06:30"

    assert rules.check_in_opens_at(datetime.date(2026, 11, 17)).time() == datetime.time(6, 30)
