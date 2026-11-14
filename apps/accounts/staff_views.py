"""Zarządzanie kontami użytkowników przez administratora."""

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.forms import SetPasswordForm
from django.core.paginator import Paginator
from django.urls import reverse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.utils.translation import ngettext
from django.views.decorators.http import require_POST

from apps.insights.models import EmployeeProfile
from apps.reservations.services import cancel_for_deactivated_user

from . import two_factor
from .decorators import admin_required
from .forms import UserCreateForm, UserEditForm, UserFilterForm
from .models import User


@admin_required
def user_list(request):
    form = UserFilterForm(request.GET)
    users = form.filter(User.objects.order_by("last_name", "first_name", "username"))
    page = Paginator(users, settings.USERS_PAGE_SIZE).get_page(request.GET.get("page"))
    query = request.GET.copy()
    query.pop("page", None)
    return render(
        request,
        "accounts/users/list.html",
        {"page": page, "form": form, "query": query.urlencode(), "total": page.paginator.count},
    )


@admin_required
def user_create(request):
    form = UserCreateForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        person = form.save()
        messages.success(
            request, _("Utworzono konto %(username)s.") % {"username": person.username}
        )
        return redirect("accounts:users")
    return render(
        request, "accounts/users/form.html", {"form": form, "title": _("Nowy użytkownik")}
    )


@admin_required
def user_edit(request, pk):
    person = get_object_or_404(User, pk=pk)
    form = UserEditForm(request.POST or None, instance=person)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, _("Zapisano zmiany."))
        return redirect("accounts:user_edit", pk=person.pk)
    return render(
        request,
        "accounts/users/edit.html",
        {"form": form, "person": person, "title": person.get_full_name() or person.username},
    )


@require_POST
@admin_required
def user_set_active(request, pk):
    """Wyłącza lub przywraca konto. Własnego konta nie można wyłączyć."""
    person = get_object_or_404(User, pk=pk)
    active = request.POST.get("active") == "1"
    if person == request.user and not active:
        messages.error(request, _("Nie możesz wyłączyć własnego konta."))
        return redirect("accounts:user_edit", pk=person.pk)
    person.is_active = active
    person.save(update_fields=["is_active"])
    if active:
        messages.success(request, _("Konto zostało przywrócone."))
    else:
        cancelled = cancel_for_deactivated_user(person)
        # ADR 0005: profil nieaktywnej osoby nie jest już potrzebny.
        EmployeeProfile.objects.filter(user=person).delete()
        messages.success(
            request,
            ngettext(
                "Konto wyłączone. Zwolniono %(count)d rezerwację.",
                "Konto wyłączone. Zwolniono %(count)d rezerwacji.",
                cancelled,
            )
            % {"count": cancelled},
        )
    return redirect("accounts:user_edit", pk=person.pk)


@admin_required
def user_set_password(request, pk):
    """Nowe hasło, np. gdy ktoś zapomniał swojego. Stare sesje tej osoby wygasają."""
    person = get_object_or_404(User, pk=pk)
    if person.pk == request.user.pk:
        # Własne hasło zmienia się ze starym hasłem – i bez wylogowania.
        return redirect("accounts:password_change")
    form = SetPasswordForm(person, request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(
            request, _("Ustawiono nowe hasło dla %(username)s.") % {"username": person.username}
        )
        return redirect("accounts:user_edit", pk=person.pk)
    return render(
        request,
        "accounts/users/form.html",
        {
            "form": form,
            "title": _("Nowe hasło – %(username)s") % {"username": person.username},
            "cancel_url": reverse("accounts:user_edit", args=[person.pk]),
        },
    )


@require_POST
@admin_required
def user_reset_two_factor(request, pk):
    """Gdy ktoś zgubi telefon i kody zapasowe – po resecie zaloguje się samym hasłem."""
    person = get_object_or_404(User, pk=pk)
    two_factor.disable_two_factor(person)
    messages.success(
        request, _("Wyłączono logowanie dwuetapowe dla %(username)s.") % {"username": person.username}
    )
    return redirect("accounts:user_edit", pk=person.pk)
