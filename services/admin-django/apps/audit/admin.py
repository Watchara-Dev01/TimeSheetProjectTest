"""Read-only Audit Log viewer with date filters (Req 10.6)."""

from django.contrib import admin

from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("occurred_at", "actor_kind", "event_type", "target_kind", "target_id", "correlation_id")
    list_filter = ("actor_kind", "event_type", "target_kind", "occurred_at")
    search_fields = ("correlation_id", "event_type", "target_id")
    date_hierarchy = "occurred_at"
    readonly_fields = [f.name for f in AuditLog._meta.get_fields()]

    def has_add_permission(self, request) -> bool:  # type: ignore[override]
        return False

    def has_change_permission(self, request, obj=None) -> bool:  # type: ignore[override]
        return False

    def has_delete_permission(self, request, obj=None) -> bool:  # type: ignore[override]
        return False
