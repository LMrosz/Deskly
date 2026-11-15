"""Treść powiadomień o zdarzeniach rezerwacji."""

from django.conf import settings
from django.urls import reverse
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


def deadline_postponed(reservation):
    """RB-09: po awarii pracownik dostaje informację o nowym terminie."""
    return send_template_email(
        reservation.user,
        "deadline_postponed",
        {
            "reservation": reservation,
            "deadline": timezone.localtime(reservation.confirmation_deadline),
        },
    )


def _cancel_url(reservation):
    from apps.reservations.tokens import make_cancel_token

    path = reverse("reservations:cancel_by_token", args=[make_cancel_token(reservation)])
    return settings.SITE_URL + path


def _reminder_context(reservation):
    return {
        "reservation": reservation,
        "deadline": timezone.localtime(reservation.confirmation_deadline),
        "cancel_url": _cancel_url(reservation),
    }


def evening_reminder(reservation):
    """RB-07: o 18:00 dnia poprzedniego, z anulowaniem jednym działaniem."""
    return send_template_email(
        reservation.user, "evening_reminder", _reminder_context(reservation)
    )


def morning_reminder(reservation):
    """RB-07: w dniu rezerwacji, przed godziną przyjścia."""
    return send_template_email(
        reservation.user, "morning_reminder", _reminder_context(reservation)
    )


def fault_reported(report, manager):
    """Zgłoszenie usterki trafia od razu do zarządcy, zamiast ginąć w mailach."""
    return send_template_email(
        manager,
        "fault_reported",
        {
            "report": report,
            "reported_at": timezone.localtime(report.reported_at),
            "reports_url": settings.SITE_URL + reverse("maintenance:list"),
        },
    )


def desk_fault_cancelled(reservation):
    """Pracownik od razu wie, że musi wybrać inne stanowisko."""
    path = reverse("reservations:new") + f"?date={reservation.date:%Y-%m-%d}"
    return send_template_email(
        reservation.user,
        "desk_fault_cancelled",
        {"reservation": reservation, "new_reservation_url": settings.SITE_URL + path},
    )


def team_day_planned(team_day, member):
    path = reverse("reservations:new") + f"?date={team_day.date:%Y-%m-%d}"
    return send_template_email(
        member,
        "team_day_planned",
        {"team_day": team_day, "booking_url": settings.SITE_URL + path},
    )


def team_day_cancelled(team, date, member):
    return send_template_email(
        member,
        "team_day_cancelled",
        {"team": team, "date": date, "reservations_url": settings.SITE_URL + reverse("reservations:mine")},
    )
