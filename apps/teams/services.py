"""Planowanie dni zespołowych przez kierownika."""

from django.db import IntegrityError, transaction

from apps.core import clock

from .exceptions import TeamDayAlreadyPast, TeamDayAlreadyPlanned, TeamDayInPast, TeamDayOnWeekend
from .models import TeamDay


def plan_team_day(team, date, note=""):
    if date < clock.today():
        raise TeamDayInPast
    if date.weekday() >= 5:
        raise TeamDayOnWeekend
    try:
        with transaction.atomic():
            team_day = TeamDay.objects.create(team=team, date=date, note=note.strip())
    except IntegrityError:
        raise TeamDayAlreadyPlanned
    transaction.on_commit(lambda: _notify_members(team_day))
    return team_day


def _notify_members(team_day):
    from apps.notifications.tasks import send_team_day_planned

    send_team_day_planned.delay(team_day.pk)


def cancel_team_day(team_day):
    """Odwołuje przyszły dzień zespołowy; członkowie dostają e-mail z odwołaniem.

    Rezerwacje członków zostają – każdy sam decyduje, czy przyjdzie mimo to.
    """
    if team_day.date < clock.today():
        raise TeamDayAlreadyPast
    team_id, date = team_day.team_id, team_day.date.isoformat()
    team_day.delete()
    transaction.on_commit(lambda: _notify_cancelled(team_id, date))


def _notify_cancelled(team_id, date):
    from apps.notifications.tasks import send_team_day_cancelled

    send_team_day_cancelled.delay(team_id, date)
