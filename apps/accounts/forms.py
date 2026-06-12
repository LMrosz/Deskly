from django import forms

from apps.core.theme import THEMES
from apps.reservations.rules import arrival_time_choices
from django.utils.translation import gettext_lazy as _

from .models import User


class ProfileForm(forms.ModelForm):
    """Dane, które użytkownik może zmienić sam."""

    class Meta:
        model = User
        fields = ["first_name", "last_name", "email"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].required = True
        self.fields["email"].help_text = _("Na ten adres wysyłamy przypomnienia i powiadomienia.")


THEME_LABELS = {
    "light": _("jasny"),
    "dark": _("ciemny"),
    "system": _("jak w systemie"),
}


class PreferencesForm(forms.ModelForm):
    """Ustawienia konta: język, motyw, powiadomienia i zwykła godzina przyjścia."""

    theme = forms.ChoiceField(label=_("Motyw"), choices=[(t, THEME_LABELS[t]) for t in THEMES])

    class Meta:
        model = User
        fields = ["language", "email_reminders", "preferred_arrival_time"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        times = [(t.strftime("%H:%M"), t.strftime("%H:%M")) for t in arrival_time_choices()]
        field = self.fields["preferred_arrival_time"]
        field.widget = forms.Select(choices=[("", "—")] + times)
        if self.instance.preferred_arrival_time:
            self.initial["preferred_arrival_time"] = self.instance.preferred_arrival_time.strftime("%H:%M")

    def clean_preferred_arrival_time(self):
        value = self.cleaned_data["preferred_arrival_time"]
        if value and value not in arrival_time_choices():
            raise forms.ValidationError(_("Wybierz jedną z dostępnych godzin."))
        return value
