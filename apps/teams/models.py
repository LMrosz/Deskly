from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _


class Team(models.Model):
    name = models.CharField(_("nazwa"), max_length=100, unique=True)
    lead = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_("kierownik"),
        on_delete=models.PROTECT,
        related_name="led_teams",
    )
    members = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        verbose_name=_("członkowie"),
        related_name="teams",
        blank=True,
    )

    class Meta:
        ordering = ["name"]
        verbose_name = _("zespół")
        verbose_name_plural = _("zespoły")

    def __str__(self):
        return self.name


class TeamDay(models.Model):
    """Dzień, w którym kierownik chce mieć zespół w biurze (spotkania, wspólna praca)."""

    team = models.ForeignKey(
        Team, verbose_name=_("zespół"), on_delete=models.CASCADE, related_name="days"
    )
    date = models.DateField(_("dzień"))
    note = models.CharField(_("cel spotkania"), max_length=200, blank=True)

    class Meta:
        ordering = ["date"]
        verbose_name = _("dzień zespołowy")
        verbose_name_plural = _("dni zespołowe")
        constraints = [
            models.UniqueConstraint(fields=["team", "date"], name="one_team_day_per_date")
        ]

    def __str__(self):
        return f"{self.team} – {self.date:%d.%m.%Y}"
