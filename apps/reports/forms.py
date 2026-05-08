from django import forms
from django.utils.translation import gettext_lazy as _

from apps.core.widgets import NativeDateInput


class PeriodForm(forms.Form):
    start = forms.DateField(label=_("Od"), widget=NativeDateInput())
    end = forms.DateField(label=_("Do"), widget=NativeDateInput())

    def clean(self):
        cleaned = super().clean()
        start, end = cleaned.get("start"), cleaned.get("end")
        if start and end and start > end:
            raise forms.ValidationError(_("Początek okresu musi być przed jego końcem."))
        return cleaned
