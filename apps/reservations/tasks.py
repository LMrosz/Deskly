from celery import shared_task

from .services import release_overdue_reservations


@shared_task
def release_overdue_reservations_task():
    """Uruchamiane co minutę przez Celery Beat (RB-05: najpóźniej 1 min po terminie)."""
    return len(release_overdue_reservations())
