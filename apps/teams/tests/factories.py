from apps.accounts.models import User
from apps.reservations.tests.factories import make_user
from apps.teams.models import Team


def make_team(name="Backend", lead=None, members=()):
    lead = lead or make_user(f"lead-{name}", role=User.Role.TEAM_LEAD)
    team = Team.objects.create(name=name, lead=lead)
    team.members.set(members)
    return team
