from celery import shared_task

from apps.reservations.models import Reservation

from . import notify


@shared_task(autoretry_for=(OSError,), retry_backoff=True, max_retries=5)
def send_reservation_released(reservation_id):
    reservation = Reservation.objects.select_related("user", "desk").get(
        pk=reservation_id
    )
    return notify.reservation_released(reservation)


@shared_task(autoretry_for=(OSError,), retry_backoff=True, max_retries=5)
def send_deadline_postponed(reservation_id):
    reservation = Reservation.objects.select_related("user", "desk").get(
        pk=reservation_id
    )
    return notify.deadline_postponed(reservation)


REMINDERS = {
    "evening": notify.evening_reminder,
    "morning": notify.morning_reminder,
}


@shared_task(autoretry_for=(OSError,), retry_backoff=True, max_retries=5)
def send_reminder(reservation_id, kind):
    reservation = Reservation.objects.select_related("user", "desk").get(
        pk=reservation_id
    )
    if reservation.status != Reservation.Status.ACTIVE:
        return False  # anulowana między wyborem a wysyłką
    return REMINDERS[kind](reservation)
