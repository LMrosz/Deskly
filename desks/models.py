from django.db import models


class Desk(models.Model):
    code = models.CharField("kod", max_length=10, unique=True)

    class Meta:
        ordering = ["code"]
        verbose_name = "stanowisko"
        verbose_name_plural = "stanowiska"

    def __str__(self):
        return self.code
