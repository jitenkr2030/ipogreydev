from django.contrib import admin

from apps.billing.models import Plan, Subscription, Invoice, Coupon


@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "monthly_price", "yearly_price",
                    "api_calls_per_month", "widget_count", "whitelabel",
                    "is_active", "is_featured")
    list_filter = ("is_active", "is_featured", "whitelabel")
    search_fields = ("code", "name")
    ordering = ("sort_order",)


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ("user", "plan", "status", "cycle", "started_at",
                    "current_period_start", "current_period_end")
    list_filter = ("status", "cycle", "plan")
    search_fields = ("user__email",)


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ("number", "user", "customer_name", "amount",
                    "gst_amount", "total_amount", "status", "issue_date", "paid_at")
    list_filter = ("status", "issue_date")
    search_fields = ("number", "user__email", "customer_name", "customer_email")
    date_hierarchy = "issue_date"


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = ("code", "discount_pct", "discount_amount",
                    "redemptions", "max_redemptions", "valid_from", "valid_to",
                    "is_active")
    list_filter = ("is_active",)
