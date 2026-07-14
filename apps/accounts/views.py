from django.conf import settings
from django.contrib.auth import views as auth_views
from django.contrib import messages
from django.contrib.messages.views import SuccessMessageMixin
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.utils.translation import gettext as _
from django.utils import translation
from django.utils.translation import gettext_lazy

from apps.core import clock
from apps.core.theme import COOKIE_MAX_AGE, THEME_COOKIE, theme_from_request

from apps.reservations.selectors import booking_summary

from .forms import PreferencesForm, ProfileForm


class LoginView(auth_views.LoginView):
    template_name = "accounts/login.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Django podstawia tu nazwę hosta; w nagłówku ma być nazwa aplikacji.
        context["site_name"] = settings.SITE_NAME
        return context


@login_required
def profile(request):
    """Panel użytkownika: dane konta, zespoły i skróty do ustawień."""
    user = request.user
    return render(
        request,
        "accounts/profile.html",
        {
            "teams": user.teams.select_related("lead").order_by("name"),
            "led_teams": user.led_teams.order_by("name"),
            "summary": booking_summary(user, clock.today()),
        },
    )


@login_required
def profile_edit(request):
    form = ProfileForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, _("Zapisano zmiany."))
        return redirect("accounts:profile")
    return render(request, "accounts/profile_edit.html", {"form": form})


class PasswordChangeView(SuccessMessageMixin, auth_views.PasswordChangeView):
    """Zmiana hasła; po zmianie użytkownik pozostaje zalogowany."""

    template_name = "accounts/password_change.html"
    success_url = reverse_lazy("accounts:profile")
    success_message = gettext_lazy("Hasło zostało zmienione.")


@login_required
def preferences(request):
    form = PreferencesForm(
        request.POST or None,
        instance=request.user,
        initial={"theme": theme_from_request(request)},
    )
    if request.method == "POST" and form.is_valid():
        user = form.save()
        translation.activate(user.language)
        messages.success(request, _("Zapisano ustawienia."))
        response = redirect("accounts:preferences")
        response.set_cookie(
            settings.LANGUAGE_COOKIE_NAME, user.language, max_age=COOKIE_MAX_AGE, samesite="Lax"
        )
        response.set_cookie(
            THEME_COOKIE,
            form.cleaned_data["theme"],
            max_age=COOKIE_MAX_AGE,
            samesite="Lax",
            httponly=True,
        )
        return response
    return render(request, "accounts/preferences.html", {"form": form})
