from django.contrib import admin

from apps.allotments.models import Registrar, AllotmentInfo, RefundStatus


@admin.register(Registrar)
class RegistrarAdmin(admin.ModelAdmin):
    list_display = ("name", "website", "ipo_count")
    search_fields = ("name",)


@admin.register(AllotmentInfo)
class AllotmentInfoAdmin(admin.ModelAdmin):
    list_display = ("ipo", "registrar", "allotment_date",
                    "total_applications", "retail_allotment_probability",
                    "refund_initiation_date", "demat_credit_date")
    list_filter = ("registrar", "allotment_date")
    search_fields = ("ipo__name",)
    readonly_fields = ("updated_at",)


@admin.register(RefundStatus)
class RefundStatusAdmin(admin.ModelAdmin):
    list_display = ("allotment", "category", "total_applications",
                    "refunded", "pending")
    search_fields = ("allotment__ipo__name",)
