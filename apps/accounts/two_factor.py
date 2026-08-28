"""Logowanie dwuetapowe: kody TOTP (RFC 6238) z aplikacji uwierzytelniającej.

Działa z Google Authenticator, Microsoft Authenticator, Aegis i podobnymi.
"""

import hashlib
import secrets

import pyotp
from django.conf import settings
from django.db import transaction

from apps.core import clock

from .models import BackupCode, TwoFactorDevice

# Akceptujemy kod z bieżącego okna 30 s oraz z jednego okna przed i po (różnice zegarów).
VALID_WINDOW = 1

BACKUP_CODE_COUNT = 10
_BACKUP_ALPHABET = "abcdefghjkmnpqrstuvwxyz23456789"  # bez 0/o, 1/l/i


def new_secret():
    return pyotp.random_base32()


def provisioning_uri(user, secret):
    """Adres otpauth:// zakodowany w kodzie QR do zeskanowania aplikacją."""
    return pyotp.TOTP(secret).provisioning_uri(
        name=user.email or user.username, issuer_name=settings.SITE_NAME
    )


def _matching_step(secret, code, at):
    """Numer okna czasowego, do którego pasuje kod, albo None."""
    code = "".join(str(code).split())
    if not code.isdigit() or len(code) != 6:
        return None
    totp = pyotp.TOTP(secret)
    step = totp.timecode(at)
    for offset in range(-VALID_WINDOW, VALID_WINDOW + 1):
        if pyotp.utils.strings_equal(totp.generate_otp(step + offset), code):
            return step + offset
    return None


def code_matches_secret(secret, code):
    """Sprawdzenie kodu przy włączaniu 2FA (urządzenie jeszcze nie istnieje)."""
    return _matching_step(secret, code, clock.now()) is not None


def verify_code(user, code):
    """Sprawdza kod z aplikacji. Ten sam kod (to samo okno) działa tylko raz."""
    with transaction.atomic():
        device = TwoFactorDevice.objects.select_for_update().filter(user=user).first()
        if device is None:
            return False
        step = _matching_step(device.secret, code, clock.now())
        if step is None or (device.last_used_step is not None and step <= device.last_used_step):
            return False
        device.last_used_step = step
        device.save(update_fields=["last_used_step"])
    return True


def has_two_factor(user):
    return user.is_authenticated and TwoFactorDevice.objects.filter(user=user).exists()


def _hash(code):
    normalized = "".join(str(code).lower().split()).replace("-", "")
    return hashlib.sha256(normalized.encode()).hexdigest()


def generate_backup_codes(user):
    """Nowy komplet kodów zapasowych; poprzednie przestają działać. Zwraca kody jawnie (pokazać raz)."""
    codes = [
        "".join(secrets.choice(_BACKUP_ALPHABET) for _ in range(4))
        + "-"
        + "".join(secrets.choice(_BACKUP_ALPHABET) for _ in range(4))
        for _ in range(BACKUP_CODE_COUNT)
    ]
    with transaction.atomic():
        BackupCode.objects.filter(user=user).delete()
        BackupCode.objects.bulk_create(BackupCode(user=user, code_hash=_hash(c)) for c in codes)
    return codes


def use_backup_code(user, code):
    """Zużywa kod zapasowy. Każdy kod działa dokładnie raz."""
    with transaction.atomic():
        backup = (
            BackupCode.objects.select_for_update()
            .filter(user=user, code_hash=_hash(code), used_at__isnull=True)
            .first()
        )
        if backup is None:
            return False
        backup.used_at = clock.now()
        backup.save(update_fields=["used_at"])
    return True


def remaining_backup_codes(user):
    return BackupCode.objects.filter(user=user, used_at__isnull=True).count()


def disable_two_factor(user):
    """Usuwa urządzenie i kody zapasowe – kolejne logowanie wymaga już tylko hasła."""
    TwoFactorDevice.objects.filter(user=user).delete()
    BackupCode.objects.filter(user=user).delete()


def is_required_for(user):
    """Czy konfiguracja wymaga od tej osoby logowania dwuetapowego."""
    return settings.REQUIRE_2FA_FOR_STAFF and (user.is_staff or not user.is_employee)
