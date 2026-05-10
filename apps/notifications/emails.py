"""Wysyłanie wiadomości e-mail do pracowników."""

from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils import translation


def send_template_email(user, template, context):
    """Wysyła e-mail z szablonu `notifications/email/<template>_{subject,body}.txt`.

    Zwraca False, gdy użytkownik nie ma adresu e-mail.
    """
    if not user.email:
        return False
    context = {"user": user, "site_name": settings.SITE_NAME, **context}
    # Wysyłka idzie z Celery, poza żądaniem – język bierzemy z profilu odbiorcy.
    with translation.override(getattr(user, "language", None) or settings.LANGUAGE_CODE):
        subject = render_to_string(
            f"notifications/email/{template}_subject.txt", context
        ).strip()
        body = render_to_string(f"notifications/email/{template}_body.txt", context)
    send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [user.email])
    return True
