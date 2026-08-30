from django.conf import settings
from django.shortcuts import redirect
from django.urls import reverse

from . import two_factor


class RequireTwoFactorMiddleware:
    """Gdy DESKLY_REQUIRE_2FA_FOR_STAFF=1, personel bez skonfigurowanej aplikacji
    trafia na stronę bezpieczeństwa i nie przejdzie dalej, dopóki jej nie włączy."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        if (
            user is not None
            and user.is_authenticated
            and two_factor.is_required_for(user)
            and not self._allowed(request.path)
            and not two_factor.has_two_factor(user)
        ):
            return redirect("accounts:security")
        return self.get_response(request)

    @staticmethod
    def _allowed(path):
        allowed = (reverse("accounts:security"), reverse("accounts:logout"), settings.STATIC_URL)
        return path.startswith(allowed)
