from django.urls import path

from apps.crm import views

urlpatterns = [
    path("", views.crm_overview, name="crm-overview"),
    path("leads/", views.leads_list, name="crm-leads"),
    path("leads/new/", views.lead_create, name="crm-lead-create"),
    path("leads/<int:pk>/stage/", views.lead_update_stage, name="crm-lead-stage"),
    path("deals/", views.deals_list, name="crm-deals"),
    path("tickets/", views.support_tickets, name="crm-tickets"),
    path("tickets/new/", views.new_support_ticket, name="crm-ticket-create"),
    path("tickets/<int:pk>/", views.ticket_detail, name="crm-ticket-detail"),
    path("contracts/", views.contracts_list, name="crm-contracts"),
]
