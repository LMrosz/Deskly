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
