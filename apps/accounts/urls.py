from django.contrib.auth import views as auth_views
from django.urls import path
from django.views.decorators.http import require_POST

from . import staff_views, views

app_name = "accounts"

urlpatterns = [
    path("login/", views.LoginView.as_view(), name="login"),
    path("login/verify/", views.login_verify, name="login_verify"),
    # Tylko POST: link w obcej stronie (np. <img src=".../logout/">) nie wyloguje.
    path("logout/", require_POST(auth_views.LogoutView.as_view()), name="logout"),
    path("profile/", views.profile, name="profile"),
    path("profile/edit/", views.profile_edit, name="profile_edit"),
    path("profile/settings/", views.preferences, name="preferences"),
    path("profile/security/", views.security, name="security"),
    path("profile/security/backup-codes/", views.security_backup_codes, name="security_backup_codes"),
    path("profile/security/disable/", views.security_disable, name="security_disable"),
    path("profile/password/", views.PasswordChangeView.as_view(), name="password_change"),
    path("users/", staff_views.user_list, name="users"),
    path("users/new/", staff_views.user_create, name="user_create"),
    path("users/<int:pk>/", staff_views.user_edit, name="user_edit"),
    path("users/<int:pk>/password/", staff_views.user_set_password, name="user_set_password"),
    path("users/<int:pk>/two-factor/reset/", staff_views.user_reset_two_factor, name="user_reset_two_factor"),
    path("users/<int:pk>/active/", staff_views.user_set_active, name="user_set_active"),
]
