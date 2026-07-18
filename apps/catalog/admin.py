from django.contrib import admin

from apps.catalog.models import Craft, Skill


@admin.register(Craft)
class CraftAdmin(admin.ModelAdmin):
    list_display = ("name", "region", "risk_level")
    list_filter = ("region", "risk_level")
    search_fields = ("name", "description")


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ("name", "craft", "level")
    list_filter = ("craft", "level")
    search_fields = ("name",)
    filter_horizontal = ("prerequisites",)
    autocomplete_fields = ("craft",)
