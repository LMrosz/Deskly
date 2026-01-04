import datetime

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core import clock
from apps.desks.models import Desk

from .rules import default_arrival_time


def _now():
    # Funkcja, a nie clock.now wprost, żeby testy mogły podmienić zegar.
    return clock.now()


class Reservation(models.Model):
    """Przypisanie jednego stanowiska jednemu pracownikowi na jeden dzień."""

    class Status(models.TextChoices):
        ACTIVE = "active", "aktywna"
        CONFIRMED = "confirmed", "potwierdzona"
        CANCELLED_ON_TIME = "cancelled_on_time", "anulowana w terminie"
        CANCELLED_LATE = "cancelled_late", "anulowana po terminie"
        RELEASED = "released", "zwolniona automatycznie"
        CANCELLED_DESK_FAULT = "cancelled_desk_fault", "anulowana – usterka"

    # Statusy, przy których rezerwacja zajmuje stanowisko (RB-01, wolne stanowisko).
    HOLDING_STATUSES = (Status.ACTIVE, Status.CONFIRMED)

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
    arrival_time = models.TimeField("godzina przyjścia", default=default_arrival_time)
    # Zapisany w bazie, bo może zostać przesunięty po awarii (RB-09), a zadanie
    # zwalniające wyszukuje po nim przeterminowane rezerwacje.
    confirmation_deadline = models.DateTimeField("termin potwierdzenia")
    status = models.CharField(
        "status",
        max_length=30,
        choices=Status.choices,
        default=Status.ACTIVE,
    )
    checked_in_at = models.DateTimeField("potwierdzono obecność", null=True, blank=True)
    evening_reminder_sent_at = models.DateTimeField(
        "wysłano przypomnienie wieczorne", null=True, blank=True
    )
    morning_reminder_sent_at = models.DateTimeField(
        "wysłano przypomnienie poranne", null=True, blank=True
    )
    created_at = models.DateTimeField("utworzono", default=_now, editable=False)

    class Meta:
        ordering = ["date", "desk__code"]
        constraints = [
            # Jedno stanowisko może być zajęte przez jedną rezerwację dziennie.
            # Ograniczenie w bazie rozstrzyga też rezerwacje złożone jednocześnie.
            models.UniqueConstraint(
                fields=["desk", "date"],
                condition=models.Q(status__in=["active", "confirmed"]),
                name="one_holding_reservation_per_desk_per_day",
            ),
            # RB-01: pracownik ma najwyżej jedną aktywną rezerwację dziennie.
            models.UniqueConstraint(
                fields=["user", "date"],
                condition=models.Q(status__in=["active", "confirmed"]),
                name="one_holding_reservation_per_user_per_day",
            ),
        ]
        indexes = [
            models.Index(fields=["date", "status"], name="reservation_date_status_idx"),
            models.Index(
                fields=["status", "confirmation_deadline"],
                name="reservation_deadline_idx",
            ),
        ]
        verbose_name = "rezerwacja"
        verbose_name_plural = "rezerwacje"

    @property
    def arrival_at(self):
        """Godzina przyjścia jako konkretna chwila w strefie czasowej biura."""
        return timezone.make_aware(datetime.datetime.combine(self.date, self.arrival_time))

    def default_confirmation_deadline(self):
        """RB-03: termin potwierdzenia = godzina przyjścia + karencja."""
        return self.arrival_at + datetime.timedelta(minutes=settings.GRACE_PERIOD_MINUTES)

    def save(self, *args, **kwargs):
        if self.confirmation_deadline is None:
            self.confirmation_deadline = self.default_confirmation_deadline()
        super().save(*args, **kwargs)

    @property
    def holds_desk(self):
        return self.status in self.HOLDING_STATUSES

    def __str__(self):
        return f"{self.desk} – {self.date:%d.%m.%Y} – {self.user}"
