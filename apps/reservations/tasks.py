from celery import shared_task

from apps.notifications.tasks import send_deadline_postponed, send_reservation_released

from .services import process_deadlines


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
