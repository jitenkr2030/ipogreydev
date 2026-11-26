from django.contrib import admin

from apps.grey_market.models import (
    DataSource, GMP, Kostak, SubjectToSauda, DataConflict,
)


@admin.register(DataSource)
class DataSourceAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "is_licensed", "reliability_score",
                    "last_successful_collection", "is_active")
    list_filter = ("category", "is_licensed", "is_active")
    search_fields = ("name", "url")


class GMPAdmin(admin.ModelAdmin):
    list_display = ("ipo", "value", "gmp_pct_calc", "source", "observed_at",
                    "verification_status", "confidence")
    list_filter = ("verification_status", "source", "observed_at")
    search_fields = ("ipo__name", "source_name")
    date_hierarchy = "observed_at"
    readonly_fields = ("collected_at",)

    def gmp_pct_calc(self, obj):
        return f"{obj.gmp_pct}%"
    gmp_pct_calc.short_description = "GMP %"


class KostakAdmin(admin.ModelAdmin):
    list_display = ("ipo", "value", "source", "observed_at",
                    "verification_status", "confidence")
    list_filter = ("verification_status", "source", "observed_at")
    search_fields = ("ipo__name", "source_name")
    date_hierarchy = "observed_at"
    readonly_fields = ("collected_at",)


class STSAdmin(admin.ModelAdmin):
    list_display = ("ipo", "value", "source", "observed_at",
                    "verification_status", "confidence")
    list_filter = ("verification_status", "source", "observed_at")
    search_fields = ("ipo__name", "source_name")
    date_hierarchy = "observed_at"
    readonly_fields = ("collected_at",)


admin.site.register(GMP, GMPAdmin)
admin.site.register(Kostak, KostakAdmin)
admin.site.register(SubjectToSauda, STSAdmin)


@admin.register(DataConflict)
class DataConflictAdmin(admin.ModelAdmin):
    list_display = ("ipo", "data_type", "value_a", "value_b",
                    "source_a", "source_b", "resolved", "detected_at")
    list_filter = ("data_type", "resolved")
    search_fields = ("ipo__name",)
