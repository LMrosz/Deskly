from django.db import models


class Desk(models.Model):
    class Status(models.TextChoices):
        OPERATIONAL = "operational", "sprawne"
        OUT_OF_ORDER = "out_of_order", "niedostępne (usterka)"

    code = models.CharField("kod", max_length=10, unique=True)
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

    @property
    def is_operational(self):
        return self.status == self.Status.OPERATIONAL
