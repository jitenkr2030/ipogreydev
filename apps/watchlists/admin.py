from django.contrib import admin

from apps.watchlists.models import (
    Watchlist, WatchlistItem, Notification, NotificationPreference,
)


class WatchlistItemInline(admin.TabularInline):
    model = WatchlistItem
    extra = 0


@admin.register(Watchlist)
class WatchlistAdmin(admin.ModelAdmin):
    list_display = ("name", "user", "is_default", "created_at")
    list_filter = ("is_default",)
    search_fields = ("name", "user__email")
    inlines = [WatchlistItemInline]


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("user", "type", "channel", "title", "is_read", "created_at")
    list_filter = ("type", "channel", "is_read")
    search_fields = ("user__email", "title", "message")
    readonly_fields = ("created_at", "read_at", "delivered_at")


@admin.register(NotificationPreference)
class NotificationPreferenceAdmin(admin.ModelAdmin):
    list_display = ("user", "on_ipo_open", "on_gmp_change",
                    "on_allotment", "on_listing", "channels")
