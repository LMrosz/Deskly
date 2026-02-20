from django.conf import settings
from django.db import models


class Team(models.Model):
    name = models.CharField("nazwa", max_length=100, unique=True)
    lead = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="kierownik",
        on_delete=models.PROTECT,
        related_name="led_teams",
    )
    members = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        verbose_name="członkowie",
        related_name="teams",
        blank=True,
    )

    class Meta:
        ordering = ["name"]
        verbose_name = "zespół"
        verbose_name_plural = "zespoły"

    def __str__(self):
        return self.name


class TeamDay(models.Model):
    """Dzień, w którym kierownik chce mieć zespół w biurze (spotkania, wspólna praca)."""

    team = models.ForeignKey(
        Team, verbose_name="zespół", on_delete=models.CASCADE, related_name="days"
    )
    date = models.DateField("dzień")
    note = models.CharField("cel spotkania", max_length=200, blank=True)

    class Meta:
        ordering = ["date"]
        verbose_name = "dzień zespołowy"
        verbose_name_plural = "dni zespołowe"
        constraints = [
            models.UniqueConstraint(fields=["team", "date"], name="one_team_day_per_date")
        ]

    def __str__(self):
        return f"{self.team} – {self.date:%d.%m.%Y}"
