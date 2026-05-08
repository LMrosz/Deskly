"""Obecność zespołu w dniach zespołowych – z rezerwacji i ewidencji zdarzeń."""

from dataclasses import dataclass

from django.utils.translation import gettext_lazy as _

from apps.reservations.models import Reservation, ReservationEvent


@dataclass(frozen=True)
class MemberPresence:
    PRESENT = _("obecny/a")
    BOOKED = _("ma rezerwację")
    ABSENT = _("brak rezerwacji")

    member: object
    state: str
    desk: object = None


def team_day_presence(team_day):
    """Stan każdego członka zespołu w danym dniu zespołowym."""
    members = list(team_day.team.members.order_by("last_name", "username"))
    reservations = (
        Reservation.objects.filter(date=team_day.date, user__in=members)
        .select_related("desk")
    )
    checked_in = set(
        reservations.filter(events__reason=ReservationEvent.Reason.CHECK_IN).values_list(
            "user_id", flat=True
        )
    )
    holding = {
        r.user_id: r
        for r in reservations.filter(status__in=Reservation.HOLDING_STATUSES)
    }

    presence = []
    for member in members:
        reservation = holding.get(member.pk)
        desk = reservation.desk if reservation else None
        if member.pk in checked_in:
            presence.append(MemberPresence(member, MemberPresence.PRESENT, desk))
        elif reservation is not None:
            presence.append(MemberPresence(member, MemberPresence.BOOKED, desk))
        else:
            presence.append(MemberPresence(member, MemberPresence.ABSENT))
    return presence


def upcoming_team_days(user, from_date):
    """Dni zespołowe zespołów, do których należy pracownik."""
    from .models import TeamDay

    return TeamDay.objects.filter(team__members=user, date__gte=from_date).select_related(
        "team"
    )
