from .decorators import can_manage_office


def permissions(request):
    user = request.user
    return {
        "can_manage_office": can_manage_office(user),
        "leads_team": user.is_authenticated and user.led_teams.exists(),
    }
