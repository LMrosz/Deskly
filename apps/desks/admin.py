from django.contrib import admin

from .models import Desk


@admin.register(Desk)
class DeskAdmin(admin.ModelAdmin):
    list_display = ["code", "status"]
    list_filter = ["status"]
    search_fields = ["code"]
