from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        EMPLOYEE = "employee", "pracownik"
        OFFICE_MANAGER = "office_manager", "zarządca biura"
        TEAM_LEAD = "team_lead", "kierownik zespołu"

    role = models.CharField(
        "rola",
        max_length=20,
        choices=Role.choices,
        default=Role.EMPLOYEE,
    )

    class Meta:
        verbose_name = "użytkownik"
        verbose_name_plural = "użytkownicy"
