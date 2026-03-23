from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        EMPLOYEE = "employee", "pracownik"
        OFFICE_MANAGER = "office_manager", "zarządca biura"
        TEAM_LEAD = "team_lead", "kierownik zespołu"
        MANAGEMENT = "management", "zarząd"

    role = models.CharField(
        "rola",
        max_length=20,
        choices=Role.choices,
        default=Role.EMPLOYEE,
    )

    class Meta:
        verbose_name = "użytkownik"
        verbose_name_plural = "użytkownicy"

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
