from django.db import models
from django.utils.translation import gettext_lazy as _


class ServiceOutage(models.Model):
    """Okres niedostępności usługi check-in (RB-09)."""

    started_at = models.DateTimeField(_("początek"), db_index=True)
    ended_at = models.DateTimeField(_("koniec"), null=True, blank=True, db_index=True)
    note = models.CharField(_("opis"), max_length=200, blank=True)

    class Meta:
        ordering = ["-started_at"]
        verbose_name = _("awaria usługi")
        verbose_name_plural = _("awarie usługi")

    def __str__(self):
        end = f"{self.ended_at:%d.%m.%Y %H:%M}" if self.ended_at else "trwa"
        return f"{self.started_at:%d.%m.%Y %H:%M} – {end}"

    @property
    def is_ongoing(self):
        return self.ended_at is None
