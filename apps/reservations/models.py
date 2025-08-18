from django.conf import settings
from django.db import models

from apps.desks.models import Desk


class Reservation(models.Model):
    """Przypisanie jednego stanowiska jednemu pracownikowi na jeden dzień."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="pracownik",
        on_delete=models.CASCADE,
        related_name="reservations",
    )
    desk = models.ForeignKey(
        Desk,
        verbose_name="stanowisko",
        on_delete=models.PROTECT,
        related_name="reservations",
    )
    date = models.DateField("dzień")
    created_at = models.DateTimeField("utworzono", auto_now_add=True)

    class Meta:
        ordering = ["date", "desk__code"]
        verbose_name = "rezerwacja"
        verbose_name_plural = "rezerwacje"

    def __str__(self):
        return f"{self.desk} – {self.date:%d.%m.%Y} – {self.user}"
