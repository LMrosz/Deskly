import uuid

from django.core.validators import RegexValidator
from django.db import models
from django.urls import reverse

desk_code_validator = RegexValidator(
    regex=r"^[A-Z0-9]+(-[A-Z0-9]+)*$",
    message="Kod może zawierać wielkie litery i cyfry oddzielone myślnikami, np. B-12.",
)


class Zone(models.Model):
    """Strefa biura (np. piętro lub skrzydło) grupująca stanowiska."""

    name = models.CharField("nazwa", max_length=50, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "strefa"
        verbose_name_plural = "strefy"

    def __str__(self):
        return self.name


class Desk(models.Model):
    class Status(models.TextChoices):
        OPERATIONAL = "operational", "sprawne"
        OUT_OF_ORDER = "out_of_order", "niedostępne (usterka)"

    code = models.CharField(
        "kod", max_length=10, unique=True, validators=[desk_code_validator]
    )
    zone = models.ForeignKey(
        Zone,
        verbose_name="strefa",
        on_delete=models.PROTECT,
        related_name="desks",
        null=True,
        blank=True,
    )
    description = models.TextField(
        "opis",
        blank=True,
        help_text="Np. wyposażenie stanowiska lub wskazówki, jak do niego trafić.",
    )
    qr_token = models.UUIDField(
        "token kodu QR",
        default=uuid.uuid4,
        unique=True,
        editable=False,
        help_text="Zakodowany w naklejce QR na stanowisku; potwierdza obecność.",
    )
    status = models.CharField(
        "stan",
        max_length=20,
        choices=Status.choices,
        default=Status.OPERATIONAL,
        db_index=True,
    )

    class Meta:
        ordering = ["code"]
        verbose_name = "stanowisko"
        verbose_name_plural = "stanowiska"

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
    def is_operational(self):
        return self.status == self.Status.OPERATIONAL
