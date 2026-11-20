from django.conf import settings
from django.contrib.auth import views as auth_views
from django.contrib import auth, messages
from django.contrib.messages.views import SuccessMessageMixin
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST
from django.utils.translation import gettext as _
from django.utils import translation
from django.utils.translation import gettext_lazy

from apps.core import clock
from apps.core.theme import COOKIE_MAX_AGE, THEME_COOKIE, theme_from_request

from apps.reservations.selectors import booking_summary

from apps.desks.qr import make_qr_svg

from . import two_factor
from .forms import AuthenticatorCodeForm, DisableTwoFactorForm, PreferencesForm, ProfileForm
from .models import TwoFactorDevice, User


class LoginView(auth_views.LoginView):
    template_name = "accounts/login.html"
    # Zalogowany nie ogląda formularza logowania – od razu trafia dalej.
    redirect_authenticated_user = True

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Django podstawia tu nazwę hosta; w nagłówku ma być nazwa aplikacji.
        context["site_name"] = settings.SITE_NAME
        return context

    def form_valid(self, form):
        """Przy włączonym 2FA hasło to dopiero pierwszy krok – logujemy po kodzie."""
        user = form.get_user()
        if not two_factor.has_two_factor(user):
            return super().form_valid(form)
        self.request.session[PENDING_LOGIN] = {
            "user": user.pk,
            "backend": user.backend,
            "next": self.get_success_url(),
        }
        return redirect("accounts:login_verify")


PENDING_LOGIN = "two_factor_pending_login"
MAX_CODE_ATTEMPTS = 5


def login_verify(request):
    """Drugi krok logowania: kod z aplikacji uwierzytelniającej."""
    pending = request.session.get(PENDING_LOGIN)
    if not pending:
        return redirect("accounts:login")
    user = User.objects.filter(pk=pending["user"], is_active=True).first()
    if user is None:
        del request.session[PENDING_LOGIN]
        return redirect("accounts:login")
    form = AuthenticatorCodeForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        code = form.cleaned_data["code"]
        if two_factor.verify_code(user, code) or two_factor.use_backup_code(user, code):
            del request.session[PENDING_LOGIN]
            auth.login(request, user, backend=pending["backend"])
            return redirect(pending["next"])
        pending["attempts"] = pending.get("attempts", 0) + 1
        if pending["attempts"] >= MAX_CODE_ATTEMPTS:
            del request.session[PENDING_LOGIN]
            messages.error(request, _("Zbyt wiele błędnych kodów. Zaloguj się ponownie."))
            return redirect("accounts:login")
        request.session[PENDING_LOGIN] = pending
        form.add_error("code", _("Nieprawidłowy kod."))
    return render(request, "accounts/login_verify.html", {"form": form, "site_name": settings.SITE_NAME})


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


PENDING_SECRET = "two_factor_pending_secret"
NEW_BACKUP_CODES = "two_factor_new_backup_codes"


@login_required
def security(request):
    """Włączanie logowania dwuetapowego: QR -> pierwszy kod -> kody zapasowe."""
    user = request.user
    if TwoFactorDevice.objects.filter(user=user).exists():
        return render(
            request,
            "accounts/security.html",
            {
                "enabled": True,
                "new_backup_codes": request.session.pop(NEW_BACKUP_CODES, None),
                "remaining_codes": two_factor.remaining_backup_codes(user),
                "disable_form": DisableTwoFactorForm(user, prefix="disable"),
                "codes_form": AuthenticatorCodeForm(prefix="codes", auto_id="id_codes_%s"),
            },
        )

    secret = request.session.get(PENDING_SECRET) or two_factor.new_secret()
    request.session[PENDING_SECRET] = secret
    form = AuthenticatorCodeForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        if two_factor.code_matches_secret(secret, form.cleaned_data["code"]):
            TwoFactorDevice.objects.create(user=user, secret=secret)
            del request.session[PENDING_SECRET]
            request.session[NEW_BACKUP_CODES] = two_factor.generate_backup_codes(user)
            messages.success(request, _("Logowanie dwuetapowe jest włączone."))
            return redirect("accounts:security")
        form.add_error("code", _("Nieprawidłowy kod. Sprawdź czas w telefonie i spróbuj ponownie."))
    return render(
        request,
        "accounts/security.html",
        {
            "enabled": False,
            "required": two_factor.is_required_for(user),
            "form": form,
            "secret": secret,
            "qr_svg": make_qr_svg(two_factor.provisioning_uri(user, secret)),
        },
    )


@require_POST
@login_required
def security_disable(request):
    user = request.user
    form = DisableTwoFactorForm(user, request.POST, prefix="disable")
    if form.is_valid():
        code = form.cleaned_data["code"]
        if two_factor.verify_code(user, code) or two_factor.use_backup_code(user, code):
            two_factor.disable_two_factor(user)
            messages.success(request, _("Logowanie dwuetapowe jest wyłączone."))
            return redirect("accounts:security")
        form.add_error("code", _("Nieprawidłowy kod."))
    return render(
        request,
        "accounts/security.html",
        {
            "enabled": True,
            "remaining_codes": two_factor.remaining_backup_codes(user),
            "disable_form": form,
        },
        status=400,
    )


@require_POST
@login_required
def security_backup_codes(request):
    """Nowa lista kodów zapasowych; stare przestają działać. Wymaga kodu z aplikacji."""
    user = request.user
    form = AuthenticatorCodeForm(request.POST, prefix="codes")
    if form.is_valid() and two_factor.verify_code(user, form.cleaned_data["code"]):
        request.session[NEW_BACKUP_CODES] = two_factor.generate_backup_codes(user)
        messages.success(request, _("Wygenerowano nowe kody zapasowe. Poprzednie już nie działają."))
    else:
        messages.error(request, _("Nieprawidłowy kod – kody zapasowe się nie zmieniły."))
    return redirect("accounts:security")
