from django.contrib import admin

from .models import ServiceOutage


@admin.register(ServiceOutage)
class ServiceOutageAdmin(admin.ModelAdmin):
    list_display = ["started_at", "ended_at", "note"]
    date_hierarchy = "started_at"
