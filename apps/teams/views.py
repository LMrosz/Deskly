from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.decorators import team_lead_required
from apps.core import clock

from .exceptions import TeamDayError
from .forms import TeamDayForm
from .models import TeamDay
from .selectors import team_day_presence
from .services import plan_team_day


@team_lead_required
def overview(request):
    teams = request.user.led_teams.prefetch_related("members")
    today = clock.today()
    rows = [
        {
            "team": team,
            "upcoming": team.days.filter(date__gte=today),
            "form": TeamDayForm(prefix=f"team-{team.pk}"),
        }
        for team in teams
    ]
    return render(request, "teams/overview.html", {"rows": rows})


@team_lead_required
@require_POST
def plan_day(request, pk):
    team = get_object_or_404(request.user.led_teams, pk=pk)
    form = TeamDayForm(request.POST, prefix=f"team-{team.pk}")
    if not form.is_valid():
        messages.error(request, "Podaj poprawną datę dnia zespołowego.")
        return redirect("teams:overview")
    try:
        day = plan_team_day(team, form.cleaned_data["date"], form.cleaned_data["note"])
    except TeamDayError as error:
        messages.error(request, str(error))
    else:
        messages.success(request, f"Zaplanowano dzień zespołowy {day.date:%d.%m.%Y}.")
    return redirect("teams:overview")


@team_lead_required
def day_detail(request, pk):
    day = get_object_or_404(
        TeamDay.objects.select_related("team"), pk=pk, team__lead=request.user
    )
    return render(
        request, "teams/day_detail.html", {"day": day, "presence": team_day_presence(day)}
    )
