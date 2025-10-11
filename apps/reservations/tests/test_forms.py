import datetime

import pytest

from apps.reservations.forms import DayForm, ReservationForm

from .factories import make_desk


def test_day_form_limits_date_picker_to_booking_horizon(set_now):
    set_now(2026, 11, 10, 12, 0)

    attrs = DayForm().fields["date"].widget.attrs

    assert attrs["min"] == "2026-11-10"
    assert attrs["max"] == "2026-11-24"


@pytest.mark.django_db
def test_reservation_form_accepts_desk_code_and_time():
    make_desk("B-12")

    form = ReservationForm(
        data={"desk": "B-12", "date": "2026-11-17", "arrival_time": "09:30"}
    )

    assert form.is_valid(), form.errors
    assert form.cleaned_data["desk"].code == "B-12"
    assert form.cleaned_data["arrival_time"] == datetime.time(9, 30)


def test_reservation_form_offers_configured_arrival_times():
    choices = ReservationForm().fields["arrival_time"].widget.choices

    assert choices[0] == ("07:00", "07:00")
    assert ReservationForm().fields["arrival_time"].initial == "09:00"
