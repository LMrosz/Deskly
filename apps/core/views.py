from django.conf import settings
from django.db import connection
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from django.views.i18n import set_language as django_set_language

from .theme import COOKIE_MAX_AGE, THEME_COOKIE, THEMES


def home(request):
    return render(request, "core/home.html")


def health(request):
    """Sprawdzenie dostępności aplikacji i bazy danych (monitoring, RB-09)."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except Exception:
        return JsonResponse({"status": "error"}, status=503)
    return JsonResponse({"status": "ok"})


@require_POST
def set_theme(request):
    """Zapisuje motyw i wraca na stronę, z której przyszedł użytkownik."""
    next_url = request.POST.get("next", "")
    if not url_has_allowed_host_and_scheme(
        next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        next_url = "core:home"
    response = redirect(next_url)
    theme = request.POST.get("theme")
    if theme in THEMES:
        response.set_cookie(
            THEME_COOKIE, theme, max_age=COOKIE_MAX_AGE, samesite="Lax", httponly=True
        )
    return response


def set_language(request):
    """Zmiana języka; zalogowanemu zapisujemy wybór (e-maile, inne urządzenia)."""
    response = django_set_language(request)
    language = request.POST.get("language")
    if (
        request.method == "POST"
        and request.user.is_authenticated
        and language in dict(settings.LANGUAGES)
    ):
        request.user.language = language
        request.user.save(update_fields=["language"])
    return response
