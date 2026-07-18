from django.contrib import admin

from apps.skills.models import Apprentice, Master, SkillAcquisition


class SkillAcquisitionInline(admin.TabularInline):
    model = SkillAcquisition
    extra = 0
    autocomplete_fields = ("skill", "validated_by")


@admin.register(Apprentice)
class ApprenticeAdmin(admin.ModelAdmin):
    list_display = ("user", "region")
    list_filter = ("region",)
    search_fields = ("user__username", "user__first_name", "user__last_name")
    autocomplete_fields = ("user",)
    inlines = [SkillAcquisitionInline]


@admin.register(Master)
class MasterAdmin(admin.ModelAdmin):
    list_display = ("user", "region", "available_slots", "years_experience")
    list_filter = ("region",)
    search_fields = ("user__username", "user__first_name", "user__last_name")
    autocomplete_fields = ("user",)
    filter_horizontal = ("crafts",)


@admin.register(SkillAcquisition)
class SkillAcquisitionAdmin(admin.ModelAdmin):
    list_display = ("apprentice", "skill", "acquired_on", "validated_by")
    list_filter = ("acquired_on", "skill__craft")
    search_fields = ("apprentice__user__username", "skill__name")
    autocomplete_fields = ("apprentice", "skill", "validated_by")
