import uuid

from django.core.validators import RegexValidator
from django.db import models
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

desk_code_validator = RegexValidator(
    regex=r"^[A-Z0-9]+(-[A-Z0-9]+)*$",
    message=_("Kod może zawierać wielkie litery i cyfry oddzielone myślnikami, np. B-12."),
)


class Zone(models.Model):
    """Strefa biura (np. piętro lub skrzydło) grupująca stanowiska."""

    name = models.CharField(_("nazwa"), max_length=50, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = _("strefa")
        verbose_name_plural = _("strefy")

    def __str__(self):
        return self.name


class Desk(models.Model):
    class Status(models.TextChoices):
        OPERATIONAL = "operational", _("sprawne")
        OUT_OF_ORDER = "out_of_order", _("niedostępne (usterka)")

    code = models.CharField(
        _("kod"), max_length=10, unique=True, validators=[desk_code_validator]
    )
    zone = models.ForeignKey(
        Zone,
        verbose_name=_("strefa"),
        on_delete=models.PROTECT,
        related_name="desks",
        null=True,
        blank=True,
    )
    description = models.TextField(
        _("opis"),
        blank=True,
        help_text=_("Np. wyposażenie stanowiska lub wskazówki, jak do niego trafić."),
    )
    qr_token = models.UUIDField(
        _("token kodu QR"),
        default=uuid.uuid4,
        unique=True,
        editable=False,
        help_text=_("Zakodowany w naklejce QR na stanowisku; potwierdza obecność."),
    )
    status = models.CharField(
        _("stan"),
        max_length=20,
        choices=Status.choices,
        default=Status.OPERATIONAL,
        db_index=True,
    )
    # Położenie na planie strefy w kratkach siatki; puste = ułożone automatycznie.
    map_x = models.PositiveSmallIntegerField(_("kolumna na planie"), null=True, blank=True)
    map_y = models.PositiveSmallIntegerField(_("wiersz na planie"), null=True, blank=True)
    map_rotation = models.PositiveSmallIntegerField(
        _("obrót na planie"), choices=[(0, "0°"), (90, "90°")], default=0
    )

    class Meta:
        ordering = ["code"]
        verbose_name = _("stanowisko")
        verbose_name_plural = _("stanowiska")

    def __str__(self):
        return self.code

    def get_absolute_url(self):
        return reverse("desks:detail", args=[self.code])

    def get_scan_url(self):
        return reverse("desks:scan", args=[self.qr_token])

    def regenerate_qr_token(self):
        """Unieważnia stary kod QR, np. gdy naklejka została skopiowana."""
        self.qr_token = uuid.uuid4()
        self.save(update_fields=["qr_token"])

    @property
    def has_map_position(self):
        return self.map_x is not None and self.map_y is not None

    @property
    def is_operational(self):
        return self.status == self.Status.OPERATIONAL
