from django.contrib import admin

from apps.subscriptions.models import SubscriptionRecord


@admin.register(SubscriptionRecord)
class SubscriptionRecordAdmin(admin.ModelAdmin):
    list_display = ("ipo", "as_of", "overall", "retail", "qib", "nii",
                    "employee", "shareholder", "is_final")
    list_filter = ("is_final", "as_of")
    search_fields = ("ipo__name",)
    date_hierarchy = "as_of"
    readonly_fields = ("created_at",)
