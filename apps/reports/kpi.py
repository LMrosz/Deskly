"""Wskaźniki KPI liczone wyłącznie z ewidencji zdarzeń rezerwacji (RB-08)."""

from dataclasses import dataclass

from apps.reservations.models import Reservation, ReservationEvent

Reason = ReservationEvent.Reason
Status = Reservation.Status


@dataclass(frozen=True)
class Ratio:
    numerator: int
    denominator: int

    @property
    def percent(self):
        if not self.denominator:
            return None
        return round(100 * self.numerator / self.denominator, 1)


def _reservations_with_event(days, **event_filters):
    return Reservation.objects.filter(
        date__in=days, **{f"events__{key}": value for key, value in event_filters.items()}
    ).distinct()


def unused_reservation_rate(days):
    """KPI-1: niewykorzystane / aktywne o godzinie przyjścia.

    Niewykorzystana = zwolniona automatycznie albo anulowana po godzinie przyjścia.
    Do mianownika nie wchodzą anulowane w terminie ani anulowane z powodu usterki.
    """
    unused = _reservations_with_event(
        days, to_status__in=[Status.RELEASED, Status.CANCELLED_LATE]
    )
    used = _reservations_with_event(days, to_status=Status.CONFIRMED)
    desk_fault = _reservations_with_event(days, reason=Reason.DESK_FAULT)

    unused_count = unused.exclude(pk__in=desk_fault).count()
    used_count = used.exclude(pk__in=desk_fault).exclude(pk__in=unused).count()
    return Ratio(unused_count, unused_count + used_count)
