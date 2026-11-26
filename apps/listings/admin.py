from django.contrib import admin

from apps.listings.models import ListingRecord, PostListingPerformance


@admin.register(ListingRecord)
class ListingRecordAdmin(admin.ModelAdmin):
    list_display = ("ipo", "issue_price", "listing_price", "listing_gain",
                    "closing_price", "listed_on", "exchange")
    list_filter = ("exchange", "listed_on")
    search_fields = ("ipo__name",)


@admin.register(PostListingPerformance)
class PostListingPerformanceAdmin(admin.ModelAdmin):
    list_display = ("ipo", "period", "price", "return_pct", "as_of")
    list_filter = ("period",)
    search_fields = ("ipo__name",)
