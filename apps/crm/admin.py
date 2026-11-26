from django.contrib import admin

from apps.crm.models import Lead, Deal, SupportTicket, TicketReply, Contact, Contract


class TicketReplyInline(admin.TabularInline):
    model = TicketReply
    extra = 0


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = ("name", "company", "email", "source", "stage",
                    "est_value", "assigned_to", "created_at")
    list_filter = ("source", "stage", "created_at")
    search_fields = ("name", "email", "company")
    date_hierarchy = "created_at"


@admin.register(Deal)
class DealAdmin(admin.ModelAdmin):
    list_display = ("name", "lead", "value", "stage", "close_date", "assigned_to")
    list_filter = ("stage",)
    search_fields = ("name", "lead__name")


@admin.register(SupportTicket)
class SupportTicketAdmin(admin.ModelAdmin):
    list_display = ("id", "subject", "user", "status", "priority",
                    "assigned_to", "created_at", "resolved_at")
    list_filter = ("status", "priority", "created_at")
    search_fields = ("subject", "user__email", "body")
    inlines = [TicketReplyInline]
    date_hierarchy = "created_at"


@admin.register(Contract)
class ContractAdmin(admin.ModelAdmin):
    list_display = ("contract_no", "customer_name", "value",
                    "effective_date", "end_date", "deal")
    list_filter = ("effective_date",)
    search_fields = ("contract_no", "customer_name")


@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "phone", "designation", "lead")
    search_fields = ("name", "email")
