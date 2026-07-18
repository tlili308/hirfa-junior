from django.contrib import admin

from apps.governance.models import MatchingConfig


@admin.register(MatchingConfig)
class MatchingConfigAdmin(admin.ModelAdmin):
    list_display = ("__str__", "max_distance_km", "abandon_threshold_days",
                    "min_hours_certification", "min_skills_certification")

    def has_add_permission(self, request):
        # Singleton : pas d'ajout si une instance existe deja.
        return not MatchingConfig.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False
