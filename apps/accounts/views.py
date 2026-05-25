from django.conf import settings
from django.contrib.auth import views as auth_views


class LoginView(auth_views.LoginView):
    template_name = "accounts/login.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Django podstawia tu nazwę hosta; w nagłówku ma być nazwa aplikacji.
        context["site_name"] = settings.SITE_NAME
        return context
