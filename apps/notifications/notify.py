"""Treść powiadomień o zdarzeniach rezerwacji."""

from django.utils import timezone

from .emails import send_template_email


def reservation_released(reservation):
    """RB-05: właściciel dostaje informację o automatycznym zwolnieniu."""
    return send_template_email(
        reservation.user,
        "reservation_released",
        {
            "reservation": reservation,
            "deadline": timezone.localtime(reservation.confirmation_deadline),
        },
    )
