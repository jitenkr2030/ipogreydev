from django.contrib import admin

from apps.companies.models import (
    Industry, Company, Promoter, ManagementPersonnel,
    FinancialRecord, RiskFactor,
)


class PromoterInline(admin.TabularInline):
    model = Promoter
    extra = 1


class ManagementInline(admin.TabularInline):
    model = ManagementPersonnel
    extra = 1


class FinancialInline(admin.TabularInline):
    model = FinancialRecord
    extra = 1


class RiskInline(admin.TabularInline):
    model = RiskFactor
    extra = 1


@admin.register(Industry)
class IndustryAdmin(admin.ModelAdmin):
    list_display = ("name", "sector")
    search_fields = ("name",)


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ("name", "industry", "sector", "city", "state", "exchange", "cin")
    list_filter = ("exchange", "sector", "industry")
    search_fields = ("name", "legal_name", "cin", "pan", "isin", "city")
    inlines = [PromoterInline, ManagementInline, FinancialInline, RiskInline]
    readonly_fields = ("created_at", "updated_at")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(FinancialRecord)
class FinancialRecordAdmin(admin.ModelAdmin):
    list_display = ("company", "period", "revenue", "profit_after_tax", "eps", "pe_ratio")
    list_filter = ("period",)
    search_fields = ("company__name", "period")
