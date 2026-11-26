from django.contrib import admin

from apps.data_mgmt.models import CollectionJob, ValidationQueue


@admin.register(CollectionJob)
class CollectionJobAdmin(admin.ModelAdmin):
    list_display = ("source", "data_type", "status", "last_run_at",
                    "next_run_at", "records_collected", "created_at")
    list_filter = ("status", "data_type", "source")
    readonly_fields = ("created_at", "started_at", "finished_at")


@admin.register(ValidationQueue)
class ValidationQueueAdmin(admin.ModelAdmin):
    list_display = ("data_type", "target_id", "field_name",
                    "issue", "status", "reviewed_by", "reviewed_at")
    list_filter = ("status", "data_type")
    search_fields = ("target_id", "field_name", "issue")
    readonly_fields = ("created_at", "reviewed_at", "reviewed_by")
