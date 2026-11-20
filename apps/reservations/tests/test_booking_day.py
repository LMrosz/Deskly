import datetime

import pytest
from django.urls import reverse

from apps.reservations.rules import default_booking_day, open_arrival_times


@pytest.fixture
def late_rules(settings):
    settings.ARRIVAL_TIME_EARLIEST = "07:00"
    settings.ARRIVAL_TIME_LATEST = "14:00"
    settings.ARRIVAL_TIME_STEP_MINUTES = 15
    settings.GRACE_PERIOD_MINUTES = 60


def test_only_times_with_a_future_deadline_are_open(set_now, late_rules):
    set_now(2026, 11, 17, 9, 10)

    times = open_arrival_times(datetime.date(2026, 11, 17))

    assert times[0] == datetime.time(8, 15)
    assert times[-1] == datetime.time(14, 0)
    assert len(open_arrival_times(datetime.date(2026, 11, 18))) == 29


def test_booking_moves_to_tomorrow_after_the_last_deadline(set_now, late_rules):
    set_now(2026, 11, 17, 14, 30)
    assert default_booking_day() == datetime.date(2026, 11, 17)

    set_now(2026, 11, 17, 15, 0)
    assert default_booking_day() == datetime.date(2026, 11, 18)


@pytest.mark.django_db
def test_late_evening_list_shows_tomorrow_without_past_times(employee_client, set_now, late_rules):
    from apps.reservations.tests.factories import make_desk

    make_desk("A-01")
    set_now(2026, 11, 17, 23, 30)

    response = employee_client.get(reverse("reservations:new"))

    assert response.context["day"] == datetime.date(2026, 11, 18)
    assert not response.context["closed"]
    assert "A-01" in response.content.decode()


@pytest.mark.django_db
def test_today_after_deadline_says_closed_and_lists_nothing(employee_client, set_now, late_rules):
    from apps.reservations.tests.factories import make_desk

    make_desk("A-01")
    set_now(2026, 11, 17, 23, 30)

    response = employee_client.get(reverse("reservations:new"), {"date": "2026-11-17"})

    assert response.context["closed"]
    assert list(response.context["page"]) == []
    assert "Pokaż następny dzień" in response.content.decode()


@pytest.mark.django_db
def test_morning_list_offers_only_reachable_times(employee_client, set_now, late_rules):
    from apps.reservations.tests.factories import make_desk

    make_desk("A-01")
    set_now(2026, 11, 17, 9, 10)

    content = employee_client.get(reverse("reservations:new")).content.decode()

    assert '<option value="08:00"' not in content
    assert '<option value="08:15"' in content
