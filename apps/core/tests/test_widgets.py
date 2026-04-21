import datetime

from django import forms
from django.utils import translation

from apps.core.widgets import NativeDateInput


class SampleForm(forms.Form):
    day = forms.DateField(widget=NativeDateInput())


def test_initial_date_rendered_in_iso_format_for_polish_locale():
    with translation.override("pl"):
        html = str(SampleForm(initial={"day": datetime.date(2026, 11, 2)})["day"])

    assert 'type="date"' in html
    assert 'value="2026-11-02"' in html
