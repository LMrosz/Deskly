from django.conf import settings
from django.db import models

from apps.core import clock
from django.utils.translation import gettext_lazy as _


def _now():
    return clock.now()


class FaultReport(models.Model):
    """Zgłoszenie usterki stanowiska (perspektywa zarządcy biura)."""

    class Status(models.TextChoices):
        NEW = "new", _("nowe")
        REPAIR_ORDERED = "repair_ordered", _("zlecono naprawę")
        RESOLVED = "resolved", _("naprawione")

    OPEN_STATUSES = (Status.NEW, Status.REPAIR_ORDERED)

    desk = models.ForeignKey(
        "desks.Desk",
        verbose_name=_("stanowisko"),
        on_delete=models.PROTECT,
        related_name="fault_reports",
    )
    reported_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_("zgłaszający"),
        on_delete=models.PROTECT,
        related_name="fault_reports",
    )
    description = models.TextField(_("opis usterki"))
    status = models.CharField(
        _("stan"), max_length=20, choices=Status.choices, default=Status.NEW, db_index=True
    )
    reported_at = models.DateTimeField(_("zgłoszono"), default=_now, editable=False)
    repair_ordered_at = models.DateTimeField(_("zlecono naprawę"), null=True, blank=True)
    resolved_at = models.DateTimeField(_("naprawiono"), null=True, blank=True)

    class Meta:
        ordering = ["-reported_at"]
        verbose_name = _("zgłoszenie usterki")
        verbose_name_plural = _("zgłoszenia usterek")

    def __str__(self):
        return f"{self.desk} – {self.get_status_display()}"

    @property
    def is_open(self):
        return self.status in self.OPEN_STATUSES
