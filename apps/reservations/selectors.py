"""Zapytania odczytujące rezerwacje i dostępność stanowisk."""

import datetime
from dataclasses import dataclass

from django.db.models import Count, Q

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


# Anulowane w terminie lub przez usterkę nie świadczą o niewykorzystaniu stanowiska.
_NOT_COUNTED = (Reservation.Status.CANCELLED_ON_TIME, Reservation.Status.CANCELLED_DESK_FAULT)


@dataclass
class BookingSummary:
    next_reservation: object
    upcoming: int
    past: int
    confirmed: int
    released: int

    @property
    def confirmed_percent(self):
        return round(100 * self.confirmed / self.past) if self.past else None


def booking_summary(user, today, days=30):
    """Najbliższa rezerwacja i obecności z ostatnich `days` dni (bez dzisiaj)."""
    upcoming = Reservation.objects.filter(
        user=user, date__gte=today, status__in=Reservation.HOLDING_STATUSES
    ).select_related("desk")
    past = Reservation.objects.filter(
        user=user, date__gte=today - datetime.timedelta(days=days), date__lt=today
    ).aggregate(
        total=Count("pk", filter=~Q(status__in=_NOT_COUNTED)),
        confirmed=Count("pk", filter=Q(status__in=Reservation.USED_STATUSES)),
        released=Count("pk", filter=Q(status=Reservation.Status.RELEASED)),
    )
    return BookingSummary(
        next_reservation=upcoming.order_by("date").first(),
        upcoming=upcoming.count(),
        past=past["total"],
        confirmed=past["confirmed"],
        released=past["released"],
    )


class MapState:
    FREE = "free"
    TAKEN = "taken"
    MINE = "mine"
    TEAMMATE = "teammate"
    OUT_OF_ORDER = "out_of_order"


@dataclass
class MapDesk:
    """Stanowisko na planie razem z tym, co widzi oglądający w danym dniu."""

    placement: object
    state: str
    person: str = ""

    @property
    def desk(self):
        return self.placement.desk


def teammates(user):
    """Osoby z tych samych zespołów (członkowie i kierownicy) – tylko je plan podpisuje."""
    from django.contrib.auth import get_user_model

    from apps.teams.models import Team

    User = get_user_model()
    teams = Team.objects.filter(Q(members=user) | Q(lead=user))
    return User.objects.filter(Q(teams__in=teams) | Q(led_teams__in=teams)).exclude(pk=user.pk).distinct()


def short_name(user):
    """„Anna K.” – wystarczy, żeby rozpoznać kolegę, bez pełnych danych na planie."""
    if user.first_name:
        initial = f" {user.last_name[0]}." if user.last_name else ""
        return user.first_name + initial
    return user.username


def map_desks(plan, day, viewer):
    reservations = Reservation.objects.filter(
        date=day,
        desk__in=[p.desk for p in plan.placements],
        status__in=Reservation.HOLDING_STATUSES,
    ).select_related("user")
    holders = {reservation.desk_id: reservation.user for reservation in reservations}
    team = set(teammates(viewer).values_list("pk", flat=True))
    result = []
    for placement in plan.placements:
        desk = placement.desk
        holder = holders.get(desk.pk)
        person = ""
        if holder is not None and holder.pk == viewer.pk:
            state = MapState.MINE
        elif holder is not None and holder.pk in team:
            state, person = MapState.TEAMMATE, short_name(holder)
        elif holder is not None:
            state = MapState.TAKEN
        elif not desk.is_operational:
            state = MapState.OUT_OF_ORDER
        else:
            state = MapState.FREE
        result.append(MapDesk(placement, state, person))
    return result
