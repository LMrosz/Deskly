from django.contrib import admin, messages
from django.db.models import Count

from .models import Desk, Zone


@admin.register(Zone)
class ZoneAdmin(admin.ModelAdmin):
    list_display = ["name", "desk_count"]
    search_fields = ["name"]

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_desk_count=Count("desks"))

    @admin.display(description="liczba stanowisk", ordering="_desk_count")
    def desk_count(self, obj):
        return obj._desk_count


@admin.register(Desk)
class DeskAdmin(admin.ModelAdmin):
    list_display = ["code", "zone", "status"]
    list_filter = ["status", "zone"]
    list_select_related = ["zone"]
    search_fields = ["code"]
    readonly_fields = ["qr_token"]
    actions = ["regenerate_qr_tokens"]

    @admin.action(description="Wygeneruj nowe kody QR")
    def regenerate_qr_tokens(self, request, queryset):
        for desk in queryset:
            desk.regenerate_qr_token()
        self.message_user(
            request,
            f"Wygenerowano nowe kody QR dla {queryset.count()} stanowisk. "
            "Wydrukuj i naklej nowe kody.",
            messages.SUCCESS,
        )
