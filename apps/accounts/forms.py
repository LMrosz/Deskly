from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.db.models import Q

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


class UserFilterForm(forms.Form):
    """Wyszukiwanie i filtrowanie listy użytkowników."""

    STATUS_CHOICES = [("", _("wszyscy")), ("active", _("aktywni")), ("inactive", _("nieaktywni"))]

    q = forms.CharField(label=_("Szukaj"), required=False)
    role = forms.ChoiceField(label=_("Rola"), required=False, choices=[("", _("wszystkie"))] + User.Role.choices)
    status = forms.ChoiceField(label=_("Status"), required=False, choices=STATUS_CHOICES)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["q"].widget.attrs.update(
            {"type": "search", "placeholder": _("imię, nazwisko, login lub e-mail")}
        )

    def filter(self, users):
        if not self.is_valid():
            return users
        data = self.cleaned_data
        for word in data["q"].split():
            users = users.filter(
                Q(first_name__icontains=word)
                | Q(last_name__icontains=word)
                | Q(username__icontains=word)
                | Q(email__icontains=word)
            )
        if data["role"]:
            users = users.filter(role=data["role"])
        if data["status"]:
            users = users.filter(is_active=data["status"] == "active")
        return users


class UserCreateForm(UserCreationForm):
    """Nowe konto zakładane przez administratora (z hasłem początkowym)."""

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ["username", "first_name", "last_name", "email", "role", "language"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].required = True


class UserEditForm(forms.ModelForm):
    """Zmiana danych i roli konta przez administratora."""

    class Meta:
        model = User
        fields = ["first_name", "last_name", "email", "role", "language"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].required = True


class AuthenticatorCodeForm(forms.Form):
    code = forms.CharField(
        label=_("Kod z aplikacji"),
        max_length=12,
        widget=forms.TextInput(
            attrs={"autocomplete": "one-time-code", "inputmode": "numeric", "autofocus": True}
        ),
    )


class DisableTwoFactorForm(AuthenticatorCodeForm):
    """Wyłączenie wymaga hasła i kodu – sama otwarta sesja nie wystarczy."""

    password = forms.CharField(label=_("Hasło"), widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}))
    field_order = ["password", "code"]

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        self.fields["code"].widget.attrs.pop("autofocus", None)

    def clean_password(self):
        password = self.cleaned_data["password"]
        if not self.user.check_password(password):
            raise forms.ValidationError(_("Nieprawidłowe hasło."))
        return password
