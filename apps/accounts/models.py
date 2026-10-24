from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _


class User(AbstractUser):
    class Role(models.TextChoices):
        EMPLOYEE = "employee", _("pracownik")
        OFFICE_MANAGER = "office_manager", _("zarządca biura")
        TEAM_LEAD = "team_lead", _("kierownik zespołu")
        MANAGEMENT = "management", _("zarząd")

    role = models.CharField(
        _("rola"),
        max_length=20,
        choices=Role.choices,
        default=Role.EMPLOYEE,
    )

    language = models.CharField(
        _("język"),
        max_length=10,
        choices=settings.LANGUAGES,
        default=settings.LANGUAGE_CODE,
        help_text=_("Język interfejsu i wiadomości e-mail."),
    )

    email_reminders = models.BooleanField(
        _("przypomnienia e-mail"),
        default=True,
        help_text=_("Wieczorne i poranne przypomnienia o rezerwacji."),
    )

    preferred_arrival_time = models.TimeField(
        _("zwykła godzina przyjścia"),
        null=True,
        blank=True,
        help_text=_("Podpowiadana przy rezerwacji stanowiska."),
    )

    # Sprzeciw wobec profilowania (art. 21 RODO): data jego wniesienia, pusto = brak.
    profiling_objected_at = models.DateTimeField(
        _("sprzeciw wobec profilowania"), null=True, blank=True
    )

    @property
    def objects_to_profiling(self):
        return self.profiling_objected_at is not None

    class Meta:
        verbose_name = _("użytkownik")
        verbose_name_plural = _("użytkownicy")

    @property
    def is_employee(self):
        return self.role == self.Role.EMPLOYEE

    @property
    def is_office_manager(self):
        return self.role == self.Role.OFFICE_MANAGER

    @property
    def is_team_lead(self):
        return self.role == self.Role.TEAM_LEAD

    @property
    def is_management(self):
        return self.role == self.Role.MANAGEMENT


class TwoFactorDevice(models.Model):
    """Aplikacja uwierzytelniająca (np. Google Authenticator) – klucz TOTP."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        verbose_name=_("użytkownik"),
        on_delete=models.CASCADE,
        related_name="two_factor",
    )
    secret = models.CharField(_("klucz"), max_length=64)
    created_at = models.DateTimeField(_("włączono"), auto_now_add=True)
    # Numer ostatnio użytego 30-sekundowego okna – ten sam kod nie zadziała drugi raz.
    last_used_step = models.BigIntegerField(null=True, blank=True)

    class Meta:
        verbose_name = _("logowanie dwuetapowe")
        verbose_name_plural = _("logowanie dwuetapowe")

    def __str__(self):
        return str(self.user)


class BackupCode(models.Model):
    """Jednorazowy kod zapasowy na wypadek utraty telefonu. Przechowujemy tylko skrót."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_("użytkownik"),
        on_delete=models.CASCADE,
        related_name="backup_codes",
    )
    code_hash = models.CharField(max_length=64)
    used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = _("kod zapasowy")
        verbose_name_plural = _("kody zapasowe")
