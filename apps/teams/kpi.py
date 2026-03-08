"""KPI kierownika zespołu: dni zespołowe z wymaganą obecnością członków."""

import datetime

from django.conf import settings

from apps.core import clock
from apps.reports.kpi import Ratio
from apps.reservations.models import Reservation, ReservationEvent

from .models import TeamDay


def present_members(team_day):
    return (
        Reservation.objects.filter(
            date=team_day.date,
            user__in=team_day.team.members.all(),
            events__reason=ReservationEvent.Reason.CHECK_IN,
        )
        .values("user_id")
        .distinct()
        .count()
    )


def has_quorum(team_day, member_count):
    threshold = settings.KPI_TEAM_PRESENCE_THRESHOLD_PERCENT
    return member_count > 0 and 100 * present_members(team_day) >= threshold * member_count


def team_days_with_quorum(start, end, teams=None):
    """Minione dni zespołowe z okresu, w których przyszło co najmniej N% członków."""
    end = min(end, clock.today() - datetime.timedelta(days=1))
    days = TeamDay.objects.filter(date__gte=start, date__lte=end).select_related("team")
    if teams is not None:
        days = days.filter(team__in=teams)

    met = total = 0
    for day in days:
        member_count = day.team.members.count()
        if member_count == 0:
            continue
        total += 1
        met += has_quorum(day, member_count)
    return Ratio(met, total)
