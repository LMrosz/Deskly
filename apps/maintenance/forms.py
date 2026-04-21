from django import forms

from apps.core.widgets import NativeDateInput

from .models import FaultReport


class FaultReportForm(forms.ModelForm):
    class Meta:
        model = FaultReport
        fields = ["description"]
        widgets = {
            "description": forms.Textarea(
                attrs={"rows": 4, "placeholder": "Np. nie działa monitor, brak krzesła."}
            )
        }


class CleaningDayForm(forms.Form):
    date = forms.DateField(label="Dzień", widget=NativeDateInput())
