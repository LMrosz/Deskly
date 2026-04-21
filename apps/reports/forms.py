from django import forms

from apps.core.widgets import NativeDateInput


class PeriodForm(forms.Form):
    start = forms.DateField(label="Od", widget=NativeDateInput())
    end = forms.DateField(label="Do", widget=NativeDateInput())

    def clean(self):
        cleaned = super().clean()
        start, end = cleaned.get("start"), cleaned.get("end")
        if start and end and start > end:
            raise forms.ValidationError("Początek okresu musi być przed jego końcem.")
        return cleaned
