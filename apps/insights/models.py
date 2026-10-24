from django.db import models
from django.utils.translation import gettext_lazy as _


class TrainedModel(models.Model):
    """Ostatnio wytrenowane parametry jednego modelu. Modele są małe (kilkadziesiąt
    liczb), więc trzymamy je w bazie jako JSON zamiast plików na dysku – każdy
    proces (web, worker) widzi tę samą wersję."""

    class Kind(models.TextChoices):
        FAULT_RISK = "fault_risk", _("ryzyko usterki")
        NO_SHOW = "no_show", _("ryzyko nieobecności")
        SEGMENTS = "segments", _("grupy pracowników")

    kind = models.CharField(_("model"), max_length=20, choices=Kind.choices, unique=True)
    parameters = models.JSONField(_("parametry"), default=dict)
    metrics = models.JSONField(_("jakość"), default=dict)
    samples = models.PositiveIntegerField(_("liczba przykładów"), default=0)
    trained_at = models.DateTimeField(_("wytrenowano"))

    class Meta:
        verbose_name = _("wytrenowany model")
        verbose_name_plural = _("wytrenowane modele")

    def __str__(self):
        return self.get_kind_display()


class EmployeeProfile(models.Model):
    """Profil zachowań rezerwacyjnych jednej osoby – przeliczany co noc."""

    user = models.OneToOneField(
        "accounts.User", on_delete=models.CASCADE, related_name="insight_profile"
    )
    segment = models.CharField(_("grupa"), max_length=30)
    features = models.JSONField(_("cechy"), default=dict)
    no_show_risk = models.FloatField(_("ryzyko nieobecności"), null=True, blank=True)
    computed_at = models.DateTimeField(_("przeliczono"))

    class Meta:
        verbose_name = _("profil pracownika")
        verbose_name_plural = _("profile pracowników")

    def __str__(self):
        return f"{self.user} – {self.segment}"


def save_model(kind, parameters, metrics, samples, trained_at):
    obj, _created = TrainedModel.objects.update_or_create(
        kind=kind,
        defaults={
            "parameters": parameters,
            "metrics": metrics,
            "samples": samples,
            "trained_at": trained_at,
        },
    )
    return obj


def load_model(kind):
    return TrainedModel.objects.filter(kind=kind).first()
