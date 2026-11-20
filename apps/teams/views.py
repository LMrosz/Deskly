from django.contrib import messages
from django.utils.translation import gettext as _
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.decorators import team_lead_required
import datetime

from django.conf import settings

from apps.core import clock

from .exceptions import TeamDayError
from .forms import TeamDayForm
from .kpi import team_days_with_quorum
from .models import TeamDay
from .selectors import team_day_presence
from .services import cancel_team_day, plan_team_day

RECENT_DAYS = 30


@team_lead_required
def overview(request):
    teams = request.user.led_teams.prefetch_related("members")
    today = clock.today()
    since = today - datetime.timedelta(days=RECENT_DAYS)
    rows = [
        {
            "team": team,
            "upcoming": team.days.filter(date__gte=today),
            "form": TeamDayForm(prefix=f"team-{team.pk}"),
            "recent": team.days.filter(date__lt=today, date__gte=since).order_by("-date"),
            "quorum": team_days_with_quorum(since, today, teams=[team]),
        }
        for team in teams
    ]
    targets = {
        "presence": settings.KPI_TEAM_PRESENCE_THRESHOLD_PERCENT,
        "days": settings.KPI_TEAM_DAYS_TARGET_PERCENT,
    }
    return render(
        request,
        "teams/overview.html",
        {"rows": rows, "targets": targets, "recent_days": RECENT_DAYS},
    )


@team_lead_required
@require_POST
def plan_day(request, pk):
    team = get_object_or_404(request.user.led_teams, pk=pk)
    form = TeamDayForm(request.POST, prefix=f"team-{team.pk}")
    if not form.is_valid():
        messages.error(request, _("Podaj poprawną datę dnia zespołowego."))
        return redirect("teams:overview")
    try:
        day = plan_team_day(team, form.cleaned_data["date"], form.cleaned_data["note"])
    except TeamDayError as error:
        messages.error(request, str(error))
    else:
        messages.success(
            request,
            _(
                "Zaplanowano dzień zespołowy %(date)s. Członkowie zespołu dostaną e-mail; "
                "pomyłkę możesz odwołać na stronie tego dnia."
            )
            % {"date": f"{day.date:%d.%m.%Y}"},
        )
    return redirect("teams:overview")


@team_lead_required
def day_detail(request, pk):
    day = get_object_or_404(
        TeamDay.objects.select_related("team"), pk=pk, team__lead=request.user
    )
    return render(
        request,
        "teams/day_detail.html",
        {"day": day, "presence": team_day_presence(day), "upcoming": day.date >= clock.today()},
    )


@team_lead_required
@require_POST
def cancel_day(request, pk):
    day = get_object_or_404(TeamDay, pk=pk, team__lead=request.user)
    date = day.date
    try:
        cancel_team_day(day)
    except TeamDayError as error:
        messages.error(request, str(error))
        return redirect("teams:day", pk=pk)
    messages.success(
        request,
        _("Odwołano dzień zespołowy %(date)s. Członkowie zespołu dostaną e-mail.")
        % {"date": f"{date:%d.%m.%Y}"},
    )
    return redirect("teams:overview")
