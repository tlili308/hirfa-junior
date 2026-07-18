from django.contrib import admin

from apps.core.models import AuditLog, ExportJob


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    """Journal d'audit en lecture seule (append-only, jamais edite a la main)."""

    list_display = ("timestamp", "action", "user", "result", "target_type", "target_id")
    list_filter = ("result", "action", "timestamp")
    search_fields = ("action", "reason")
    date_hierarchy = "timestamp"
    ordering = ("-timestamp",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ExportJob)
class ExportJobAdmin(admin.ModelAdmin):
    list_display = ("id", "job_type", "object_id", "status", "user", "created_at", "finished_at")
    list_filter = ("status", "job_type")
    readonly_fields = ("result",)
