from celery import shared_task

from apps.notifications.tasks import (
    send_deadline_postponed,
    send_reminder,
    send_reservation_released,
)

from .services import (
    claim_evening_reminders,
    claim_morning_reminders,
    process_deadlines,
)


@shared_task
def release_overdue_reservations_task():
    """Uruchamiane co minutę przez Celery Beat.

    RB-09 (przesunięcie terminów po awarii), potem RB-05 (zwolnienie najpóźniej
    1 minutę po terminie). Powiadomienia idą osobnymi zadaniami, żeby wolny
    serwer poczty nie opóźniał zwalniania kolejnych stanowisk.
    """
    postponed, released = process_deadlines()
    for reservation in postponed:
        send_deadline_postponed.delay(reservation.pk)
    for reservation in released:
        send_reservation_released.delay(reservation.pk)
    return {"postponed": len(postponed), "released": len(released)}


@shared_task
def send_due_reminders_task():
    """Uruchamiane co minutę: przypomnienia wieczorne i poranne (RB-07)."""
    evening = claim_evening_reminders()
    morning = claim_morning_reminders()
    for reservation in evening:
        send_reminder.delay(reservation.pk, "evening")
    for reservation in morning:
        send_reminder.delay(reservation.pk, "morning")
    return {"evening": len(evening), "morning": len(morning)}
