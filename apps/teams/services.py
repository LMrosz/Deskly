"""Planowanie dni zespołowych przez kierownika."""

from django.db import IntegrityError, transaction

from apps.core import clock

from .exceptions import TeamDayAlreadyPlanned, TeamDayInPast, TeamDayOnWeekend
from .models import TeamDay


def plan_team_day(team, date, note=""):
    if date < clock.today():
        raise TeamDayInPast
    if date.weekday() >= 5:
        raise TeamDayOnWeekend
    try:
        with transaction.atomic():
            return TeamDay.objects.create(team=team, date=date, note=note.strip())
    except IntegrityError:
        raise TeamDayAlreadyPlanned
