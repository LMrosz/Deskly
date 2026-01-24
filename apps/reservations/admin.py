from django.contrib import admin

from .models import Reservation, ReservationEvent


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ["date", "arrival_time", "desk", "user", "status", "checked_in_at"]
    list_filter = ["status", "date"]
    list_select_related = ["desk", "user"]
    search_fields = ["desk__code", "user__username", "user__last_name"]
    date_hierarchy = "date"
    raw_id_fields = ["user", "desk"]


@admin.register(ReservationEvent)
class ReservationEventAdmin(admin.ModelAdmin):
    """Tylko do odczytu – ewidencji nie można zmieniać (RB-08)."""

    list_display = ["occurred_at", "reservation", "from_status", "to_status", "reason"]
    list_filter = ["reason", "to_status"]
    list_select_related = ["reservation__desk", "reservation__user"]
    date_hierarchy = "occurred_at"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
