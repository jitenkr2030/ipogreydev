from django.contrib import admin

from apps.api_platform.models import (
    APIKey, APIUsageLog, WebhookEndpoint, WebhookDelivery, WidgetConfig,
)


@admin.register(APIKey)
class APIKeyAdmin(admin.ModelAdmin):
    list_display = ("user", "name", "masked", "is_active", "is_sandbox",
                    "daily_quota", "calls_today", "total_calls",
                    "last_used_at", "created_at")
    list_filter = ("is_active", "is_sandbox")
    search_fields = ("user__email", "name", "key_hash")
    readonly_fields = ("key_hash", "last_four", "created_at",
                       "last_used_at", "total_calls", "revoked_at")


@admin.register(APIUsageLog)
class APIUsageLogAdmin(admin.ModelAdmin):
    list_display = ("api_key", "user", "method", "path", "endpoint",
                    "status_code", "response_ms", "created_at")
    list_filter = ("method", "status_code", "created_at")
    search_fields = ("path", "endpoint", "user__email")
    date_hierarchy = "created_at"
    readonly_fields = ("created_at",)


@admin.register(WebhookEndpoint)
class WebhookEndpointAdmin(admin.ModelAdmin):
    list_display = ("user", "url", "is_active", "last_delivery_at",
                    "last_status", "failure_count", "created_at")
    list_filter = ("is_active",)


@admin.register(WebhookDelivery)
class WebhookDeliveryAdmin(admin.ModelAdmin):
    list_display = ("webhook", "event_type", "success", "status_code", "created_at")
    list_filter = ("success", "event_type")


@admin.register(WidgetConfig)
class WidgetConfigAdmin(admin.ModelAdmin):
    list_display = ("name", "widget_type", "user", "organisation",
                    "theme", "width", "height", "views_count", "is_active")
    list_filter = ("widget_type", "theme", "is_active")
    search_fields = ("name", "user__email")
    readonly_fields = ("embed_token", "views_count", "created_at")
