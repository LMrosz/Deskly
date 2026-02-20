from django.contrib import admin

from .models import Team, TeamDay


@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = ["name", "lead"]
    list_select_related = ["lead"]
    search_fields = ["name"]
    filter_horizontal = ["members"]


@admin.register(TeamDay)
class TeamDayAdmin(admin.ModelAdmin):
    list_display = ["team", "date", "note"]
    list_filter = ["team"]
    date_hierarchy = "date"
