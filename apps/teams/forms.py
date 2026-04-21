from django import forms

from apps.core.widgets import NativeDateInput

from .models import TeamDay


class TeamDayForm(forms.ModelForm):
    class Meta:
        model = TeamDay
        fields = ["date", "note"]
        widgets = {"date": NativeDateInput()}
