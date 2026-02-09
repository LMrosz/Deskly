from django.conf import settings
from django.db import models

from apps.core import clock


def _now():
    return clock.now()


class FaultReport(models.Model):
    """Zgłoszenie usterki stanowiska (perspektywa zarządcy biura)."""

    class Status(models.TextChoices):
        NEW = "new", "nowe"
        REPAIR_ORDERED = "repair_ordered", "zlecono naprawę"
        RESOLVED = "resolved", "naprawione"

    OPEN_STATUSES = (Status.NEW, Status.REPAIR_ORDERED)

    desk = models.ForeignKey(
        "desks.Desk",
        verbose_name="stanowisko",
        on_delete=models.PROTECT,
        related_name="fault_reports",
    )
    reported_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="zgłaszający",
        on_delete=models.PROTECT,
        related_name="fault_reports",
    )
    description = models.TextField("opis usterki")
    status = models.CharField(
        "stan", max_length=20, choices=Status.choices, default=Status.NEW, db_index=True
    )
    reported_at = models.DateTimeField("zgłoszono", default=_now, editable=False)
    repair_ordered_at = models.DateTimeField("zlecono naprawę", null=True, blank=True)
    resolved_at = models.DateTimeField("naprawiono", null=True, blank=True)

    class Meta:
        ordering = ["-reported_at"]
        verbose_name = "zgłoszenie usterki"
        verbose_name_plural = "zgłoszenia usterek"

    def __str__(self):
        return f"{self.desk} – {self.get_status_display()}"

    @property
    def is_open(self):
        return self.status in self.OPEN_STATUSES
