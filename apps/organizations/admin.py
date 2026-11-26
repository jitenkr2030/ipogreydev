from django.contrib import admin

from apps.organizations.models import Organization


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ("name", "type", "plan", "member_count",
                    "is_active", "is_whitelabel", "created_at")
    list_filter = ("type", "is_active", "is_whitelabel", "plan")
    search_fields = ("name", "legal_name", "gstin", "city")
    readonly_fields = ("created_at", "updated_at")
    filter_horizontal = ()
