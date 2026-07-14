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
