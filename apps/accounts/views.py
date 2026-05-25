from django.conf import settings
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.shortcuts import render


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
