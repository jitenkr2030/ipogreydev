from django.contrib import admin

from apps.core.models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "actor", "action", "summary", "ip_address")
    list_filter = ("action", "created_at")
    search_fields = ("summary", "actor__email", "target_model")
    readonly_fields = ("created_at", "actor", "action", "target_model",
                       "target_id", "summary", "payload", "ip_address")
