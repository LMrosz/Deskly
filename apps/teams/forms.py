from django import forms

from .models import TeamDay


class TeamDayForm(forms.ModelForm):
    class Meta:
        model = TeamDay
        fields = ["date", "note"]
        widgets = {"date": forms.DateInput(attrs={"type": "date"})}
