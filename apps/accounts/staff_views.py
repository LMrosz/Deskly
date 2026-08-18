"""Zarządzanie kontami użytkowników przez administratora."""

from django.conf import settings
from django.contrib import messages
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _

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
