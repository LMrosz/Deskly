from django import forms
from django.utils.translation import gettext_lazy as _

from apps.core.widgets import NativeDateInput

from .models import FaultReport


class FaultReportForm(forms.ModelForm):
    class Meta:
        model = FaultReport
        fields = ["description"]
        widgets = {
            "description": forms.Textarea(
                attrs={"rows": 4, "placeholder": _("Np. nie działa monitor, brak krzesła.")}
            )
        }


class CleaningDayForm(forms.Form):
    date = forms.DateField(label=_("Dzień"), widget=NativeDateInput())
