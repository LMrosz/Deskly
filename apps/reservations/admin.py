from django.contrib import admin

from .models import Reservation


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ["date", "arrival_time", "desk", "user", "status", "checked_in_at"]
    list_filter = ["status", "date"]
    list_select_related = ["desk", "user"]
    search_fields = ["desk__code", "user__username", "user__last_name"]
    date_hierarchy = "date"
    raw_id_fields = ["user", "desk"]
