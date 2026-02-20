from apps.desks.models import Desk
from apps.reservations.models import Reservation, ReservationEvent


def used_desks(date):
    """Stanowiska, na których danego dnia ktoś potwierdził obecność – do sprzątania."""
    used = Reservation.objects.filter(
        date=date, events__reason=ReservationEvent.Reason.CHECK_IN
    ).values("desk_id")
    return Desk.objects.filter(pk__in=used).select_related("zone")
