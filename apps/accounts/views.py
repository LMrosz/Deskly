from django.conf import settings
from django.contrib.auth import views as auth_views
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils.translation import gettext as _

from .forms import ProfileForm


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
