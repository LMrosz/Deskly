import datetime

from django import forms
from django.conf import settings
from django.utils.translation import gettext_lazy as _

from apps.core import clock
from apps.core.widgets import NativeDateInput
from apps.desks.models import Desk

from .rules import arrival_time_choices, default_arrival_time


def _time_choices():
    return [(t.strftime("%H:%M"), t.strftime("%H:%M")) for t in arrival_time_choices()]


class DayForm(forms.Form):
    """Wybór dnia, dla którego pokazujemy wolne stanowiska."""

    date = forms.DateField(label=_("Dzień"), widget=NativeDateInput())

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        today = clock.today()
        last_day = today + datetime.timedelta(days=settings.BOOKING_HORIZON_DAYS)
        self.fields["date"].widget.attrs.update(
            {"min": today.isoformat(), "max": last_day.isoformat()}
        )


class ReservationForm(forms.Form):
    desk = forms.ModelChoiceField(
        queryset=Desk.objects.all(), to_field_name="code", widget=forms.HiddenInput
    )
    date = forms.DateField(widget=forms.HiddenInput)
    arrival_time = forms.TimeField(label=_("Godzina przyjścia"), widget=forms.Select)

    def __init__(self, *args, preferred_arrival=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["arrival_time"].widget.choices = _time_choices()
        if preferred_arrival not in arrival_time_choices():
            preferred_arrival = default_arrival_time()
        self.fields["arrival_time"].initial = preferred_arrival.strftime("%H:%M")
