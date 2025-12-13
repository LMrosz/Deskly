"""Ustawienia używane przez pytest."""

from .base import *  # noqa: F401,F403

# Szybsze hashowanie haseł przyspiesza testy tworzące użytkowników.
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

# Zadania wykonują się od razu, bez brokera.
CELERY_TASK_ALWAYS_EAGER = True
