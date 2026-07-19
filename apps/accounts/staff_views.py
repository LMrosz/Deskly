"""Zarządzanie kontami użytkowników przez administratora."""

from django.conf import settings
from django.core.paginator import Paginator
from django.shortcuts import render

from .decorators import admin_required
from .forms import UserFilterForm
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
