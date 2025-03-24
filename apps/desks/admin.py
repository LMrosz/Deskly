from django.contrib import admin

from .models import Desk


@admin.register(Desk)
class DeskAdmin(admin.ModelAdmin):
    list_display = ["code"]
    search_fields = ["code"]
