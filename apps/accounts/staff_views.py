"""Zarządzanie kontami użytkowników przez administratora."""

from django.conf import settings
from django.core.paginator import Paginator
from django.shortcuts import render

from .decorators import admin_required
from .models import User


@admin_required
def user_list(request):
    users = User.objects.order_by("last_name", "first_name", "username")
    page = Paginator(users, settings.USERS_PAGE_SIZE).get_page(request.GET.get("page"))
    return render(request, "accounts/users/list.html", {"page": page})
