from django.contrib import admin

from apps.ipos.models import IPO, IPOEvent


class IPOEventInline(admin.TabularInline):
    model = IPOEvent
    extra = 1


@admin.register(IPO)
class IPOAdmin(admin.ModelAdmin):
    list_display = (
        "name", "ipo_type", "status", "price_band_low", "price_band_high",
        "issue_size", "lot_size", "open_date", "close_date", "listing_date",
    )
    list_filter = ("ipo_type", "status", "exchange", "sector")
    search_fields = ("name", "symbol", "isin", "company__name", "registrar")
    date_hierarchy = "open_date"
    inlines = [IPOEventInline]
    readonly_fields = ("created_at", "updated_at", "views_count")
    prepopulated_fields = {"slug": ("name",)}
    fieldsets = (
        ("Identity", {"fields": (
            "name", "slug", "symbol", "isin", "ipo_type", "status",
            "company", "industry", "sector", "sub_sector",
        )}),
        ("Pricing", {"fields": (
            "price_band_low", "price_band_high", "face_value",
            "issue_size", "fresh_issue", "offer_for_sale",
            "lot_size", "minimum_investment",
        )}),
        ("Reservation %", {"fields": (
            "retail_reservation", "qib_reservation", "nii_reservation",
            "employee_reservation", "shareholder_reservation",
        )}),
        ("Dates", {"fields": (
            "open_date", "close_date", "allotment_date",
            "refund_date", "demat_credit_date", "listing_date",
        )}),
        ("Listing", {"fields": (
            "listing_price", "listing_open_price", "listing_close_price",
            "listing_high", "listing_low",
        )}),
        ("Parties", {"fields": (
            "exchange", "registrar", "registrar_website",
            "lead_managers", "syndicate_members",
        )}),
        ("Documents", {"fields": ("drhp_url", "rhp_url", "prospectus_url")}),
        ("Description", {"fields": ("objects_of_issue", "brief_description")}),
        ("Meta", {"fields": ("is_featured", "views_count", "created_at", "updated_at")}),
    )


@admin.register(IPOEvent)
class IPOEventAdmin(admin.ModelAdmin):
    list_display = ("ipo", "event_type", "event_date", "note")
    list_filter = ("event_type",)
    search_fields = ("ipo__name", "note")
