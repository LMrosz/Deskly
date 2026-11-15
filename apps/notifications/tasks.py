from celery import shared_task

from apps.reservations.models import Reservation

from . import notify


@shared_task(autoretry_for=(OSError,), retry_backoff=True, max_retries=5)
def send_reservation_released(reservation_id):
    reservation = Reservation.objects.select_related("user", "desk").get(
        pk=reservation_id
    )
    return notify.reservation_released(reservation)


@shared_task(autoretry_for=(OSError,), retry_backoff=True, max_retries=5)
def send_deadline_postponed(reservation_id):
    reservation = Reservation.objects.select_related("user", "desk").get(
        pk=reservation_id
    )
    return notify.deadline_postponed(reservation)


REMINDERS = {
    "evening": notify.evening_reminder,
    "morning": notify.morning_reminder,
}


@shared_task(autoretry_for=(OSError,), retry_backoff=True, max_retries=5)
def send_reminder(reservation_id, kind):
    reservation = Reservation.objects.select_related("user", "desk").get(
        pk=reservation_id
    )
    if reservation.status != Reservation.Status.ACTIVE:
        return False  # anulowana między wyborem a wysyłką
    return REMINDERS[kind](reservation)


@shared_task(autoretry_for=(OSError,), retry_backoff=True, max_retries=5)
def send_fault_reported(report_id):
    from apps.accounts.models import User
    from apps.maintenance.models import FaultReport

    report = FaultReport.objects.select_related("desk", "reported_by").get(pk=report_id)
    managers = User.objects.filter(
        role=User.Role.OFFICE_MANAGER, is_active=True
    ).exclude(email="")
    return sum(notify.fault_reported(report, manager) for manager in managers)


@shared_task(autoretry_for=(OSError,), retry_backoff=True, max_retries=5)
def send_desk_fault_cancelled(reservation_id):
    reservation = Reservation.objects.select_related("user", "desk").get(
        pk=reservation_id
    )
    return notify.desk_fault_cancelled(reservation)


@shared_task(autoretry_for=(OSError,), retry_backoff=True, max_retries=5)
def send_team_day_planned(team_day_id):
    from apps.teams.models import TeamDay

    team_day = TeamDay.objects.select_related("team__lead").get(pk=team_day_id)
    members = team_day.team.members.filter(is_active=True)
    return sum(notify.team_day_planned(team_day, member) for member in members)


@shared_task(autoretry_for=(OSError,), retry_backoff=True, max_retries=5)
def send_team_day_cancelled(team_id, date):
    import datetime

    from apps.teams.models import Team

    team = Team.objects.select_related("lead").get(pk=team_id)
    day = datetime.date.fromisoformat(date)
    members = team.members.filter(is_active=True)
    return sum(notify.team_day_cancelled(team, day, member) for member in members)
