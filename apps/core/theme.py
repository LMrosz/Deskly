"""Wybór motywu (jasny / ciemny / systemowy) zapamiętany w ciasteczku."""

THEME_COOKIE = "deskly_theme"
THEMES = ("light", "dark", "system")
DEFAULT_THEME = "system"
COOKIE_MAX_AGE = 365 * 24 * 60 * 60


def theme_from_request(request):
    theme = request.COOKIES.get(THEME_COOKIE, DEFAULT_THEME)
    return theme if theme in THEMES else DEFAULT_THEME
