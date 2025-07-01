from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def can_manage_office(user):
    return user.is_authenticated and (user.is_staff or user.is_office_manager)


def office_manager_required(view):
    """Gość trafia na logowanie, zalogowany pracownik dostaje 403."""

    @login_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not can_manage_office(request.user):
            raise PermissionDenied
        return view(request, *args, **kwargs)

    return wrapper
