from .decorators import can_manage_office, can_view_statistics


def permissions(request):
    user = request.user
    return {
        "can_manage_office": can_manage_office(user),
        "can_view_statistics": can_view_statistics(user),
        "leads_team": user.is_authenticated and user.led_teams.exists(),
    }
