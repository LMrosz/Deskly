from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def can_manage_office(user):
    return user.is_authenticated and (user.is_staff or user.is_office_manager)


def can_manage_users(user):
    """Konta użytkowników zakłada i zmienia administrator (is_staff)."""
    return user.is_authenticated and user.is_staff


def can_view_statistics(user):
    """Statystyki biura: zarząd i zarządca biura."""
    return user.is_authenticated and (
        user.is_staff or user.is_office_manager or user.is_management
    )


def statistics_required(view):
    @login_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not can_view_statistics(request.user):
            raise PermissionDenied
        return view(request, *args, **kwargs)

    return wrapper


def office_manager_required(view):
    """Gość trafia na logowanie, zalogowany pracownik dostaje 403."""

    @login_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not can_manage_office(request.user):
            raise PermissionDenied
        return view(request, *args, **kwargs)

    return wrapper


def team_lead_required(view):
    """Widoki kierownika zespołu: tylko osoby, które prowadzą jakiś zespół."""

    @login_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.led_teams.exists():
            raise PermissionDenied
        return view(request, *args, **kwargs)

    return wrapper


def admin_required(view):
    @login_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not can_manage_users(request.user):
            raise PermissionDenied
        return view(request, *args, **kwargs)

    return wrapper
