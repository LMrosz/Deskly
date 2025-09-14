"""Zapytania odczytujące rezerwacje i dostępność stanowisk."""

from apps.desks.models import Desk

from .models import Reservation


def free_desks(date):
    """Wolne stanowisko: sprawne i bez aktywnej ani potwierdzonej rezerwacji."""
    taken = Reservation.objects.filter(
        date=date, status__in=Reservation.HOLDING_STATUSES
    ).values("desk_id")
    return (
        Desk.objects.filter(status=Desk.Status.OPERATIONAL)
        .exclude(pk__in=taken)
        .select_related("zone")
    )


def upcoming_reservations(user, from_date):
    return (
        Reservation.objects.filter(user=user, date__gte=from_date)
        .select_related("desk", "desk__zone")
        .order_by("date")
    )
