from django.contrib import admin

from .models import FaultReport


@admin.register(FaultReport)
class FaultReportAdmin(admin.ModelAdmin):
    list_display = ["desk", "status", "reported_by", "reported_at", "repair_ordered_at"]
    list_filter = ["status"]
    list_select_related = ["desk", "reported_by"]
    search_fields = ["desk__code", "description"]
    readonly_fields = ["reported_at"]
