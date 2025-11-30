from celery import shared_task

from apps.notifications.tasks import send_reservation_released

from .services import release_overdue_reservations


@shared_task
def release_overdue_reservations_task():
    """Uruchamiane co minutę przez Celery Beat (RB-05: najpóźniej 1 min po terminie).

    Powiadomienia idą osobnymi zadaniami, żeby wolny serwer poczty nie
    opóźniał zwalniania kolejnych stanowisk.
    """
    released = release_overdue_reservations()
    for reservation in released:
        send_reservation_released.delay(reservation.pk)
    return len(released)
