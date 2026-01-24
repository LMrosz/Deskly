"""Zapis do ewidencji zdarzeń (RB-08). Wywoływane w tej samej transakcji co zmiana."""

from apps.core import clock

from ..models import ReservationEvent


def record_event(reservation, reason, from_status, at=None):
    return ReservationEvent.objects.create(
        reservation=reservation,
        from_status=from_status,
        to_status=reservation.status,
        reason=reason,
        occurred_at=at or clock.now(),
    )


def record_events(reservation_ids, reason, from_status, to_status, at=None):
    """Wersja zbiorcza dla zadań cyklicznych (setki rezerwacji naraz)."""
    occurred_at = (at or clock.now()).replace(microsecond=0)
    ReservationEvent.objects.bulk_create(
        ReservationEvent(
            reservation_id=pk,
            from_status=from_status,
            to_status=to_status,
            reason=reason,
            occurred_at=occurred_at,
        )
        for pk in reservation_ids
    )
