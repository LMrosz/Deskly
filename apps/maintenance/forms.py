from django import forms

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
